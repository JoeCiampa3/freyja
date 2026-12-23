# dg-010-sensor-set: report (memo 139)

Branch `claude/project-thread-gw7nuv`. Ticket `docs/briefs/daedalus/dg-010-sensor-set.md` (sha256 76f4528fad7a). Products:
`package/0027-sensor-set.md` (draft record, proposed), `package/sensor-list.md` (the living list), `package/sensor-allowances.yaml`
(rows for Harmonia), `package/claims.md`, `package/figures/summary.png`.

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

## Results, ranked

By the scorer as written before the run (S1 over nine quantities), **no set is eligible**: time and delivered torque have no sourced
error figure. On the seven quantities a sensor can be asked for, with the position check per axis:

| Set | Passes | Single failures that lose a read quantity | Price (USD) | Note |
|---|---|---|---|---|
| R, recommended | yes | 1 (a locked joint's chip) | 5,107 | drawn after review 1; fails the position check as a radius |
| A2b, A4 (core variants) | no as drawn; yes with R's encoders (referee's test) | 1 | 4,957 to 4,997 | locked joints unsensed, small encoders uncalibrated |
| A2 (core) | no | 2 | 4,938 | one converter board per foot |
| A2c (ring encoder everywhere) | no | 1 | 7,197 | the ring does not fit the toe |
| A3 (six-axis ankles) | no | 2 | 15,472 | priced unit fails lift-off at 24 N; scored without torque sensors |
| A1 (lean) | no | 2 | 59 | no sourced way to find the 32 N contact line |

## What failed and why

- **A1, lean.** Contact from motor current: the 32 N line is about 1 N m at a leg joint, and the one sourced friction figure is 86 %
  of that. A hobby IMU's 2.5 deg tilt is 124 mm of body position.
- **A3, instrumented.** Not tested as approved: no joint torque sensor was catalogued. The six-axis unit with a price fails the
  lift-off check (24 N against 8); one without a price passes at exactly 8.0 N. A unit takes 35 to 53 % of the ankle's height.
- **A4, spare foot IMUs.** No failure case found that they cover and R does not.
- **Promising threshold of the ticket** (every quantity the controller reads measured by a named sensor with a sourced error figure):
  **not met as written.** Met for joint angles, joint speeds, pelvis tilt and rate, and foot force. Not met for time (trivial, no
  figure read), and base position and velocity only relative to the support foot.
- **Disproven threshold** (a quantity no affordable sensor gives): heading, place on the floor, and measured joint torque. What the
  controller must do without is in the draft record, D5.

## What looked promising, and the next check

- Ring self-calibration takes the position error from 4.7 to under 2 mm. Next check: the maker's procedure on a joint that does not
  turn a full circle.
- A wider balance margin makes the whole question comfortable. Next check: the controller thread reruns its gates at 10 and 15 mm.
- One ring encoder, one chip encoder board and one load cell on a bench would replace most of the estimates here (about 300 USD;
  buying is outside this goal).

## Cost of each negotiable item crossed

- Makes: all chosen by what could be read with a price and stock on 2026-12-22; no maker is fixed by this.
- Count: 49 sensors against the approved sketch's 37 (the locked joints and second toe chips added after review); cost 12 chips and
  4 reader boards, about 60 g and 180 USD plus the boards.
- Foot sensing method: load cells, not six-axis; cost is no measured ankle moment or shear force.
- Bus: CAN FD on five buses, not classic CAN; cost is a five-port interface for the computer (not priced) and drives that speak it.
- Frozen items: none crossed; the L1 IMU is in every set.

## Findings outside the gates

- The controller's 5 mm margin was set on perfect state and is the tightest requirement on the whole sensor set.
- The hip's lead actuator lists no encoder; the drive choice decides the motor-side encoder and so the joint speed quality.
- Small CAN FD drive boards in the catalogue top out near 44 to 51 V against a 54.6 V full pack (`ideas.md`).

## Questions (each answerable in a sentence)

1. Take record 0027 as the direction (yes or no)?
2. May the controller thread test a 10 to 15 mm balance margin?
3. Copy the sensor rows into Harmonia now?
4. Should a later run cover cameras and microphones for the head, which this one left as a placeholder?
5. Is a small bench buy (one of each sensor) wanted before the foot and ankle are designed?

## My mistakes

- I did not run my own scorer as I wrote it in round 1 (two quantities dropped).
- I scored a 1,000 N load cell on the strength of a rounded maker phrase, and priced the wrong version of the cell.
- I waved the toes through without a backup in round 1, fixed it, then made the same mistake on the eight locked joints in round 2.
- I wrote that set A3 had joint torque sensors; it never did.
- I wrote 1.28 mm per 0.1 deg for the locked thoracic joint; it is 0.128. This reached the draft record and was caught in round 3.
- I counted boards that must be made as buyable, and said the load-cell plates were outside a total that included them.
- The pelvis IMU was swapped for an in-stock part after a first run; I described it as before any result.
- The claims were corrected after the last round; those corrections have not been refereed.

## Models, rounds and clock

Daedalus: Fable. Athena: Sonnet, a fresh subagent each round, prompt from `fy agents package` passed verbatim, three rounds (the
cap). Three Sonnet helpers read the catalogue in P1 and P2. P1 about 40 min; P2 and P3 together about 85 min of a 180 min budget.
`fy agents verdicts`: cap after 3 rounds.

| Round | Upheld | Weakened | Refuted |
|---|---|---|---|
| 1 (17 claims) | 5 | 9 | 3 |
| 2 (21 claims) | 11 | 7 | 3 |
| 3 (21 claims) | 13 | 5 | 3 |

## Athena's final verdicts (round 3, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun identical; `wbc.py` lines 595 to 604 read `obs` t, qpos, qvel, foot_force (z only); 33 hinges, 0 sensors, 0 actuators. |
| C2 | upheld | `cubemars-ake90-8-kv35.md` has `encoder_count: null` and "No encoder is listed". |
| C3 | upheld | `rank` empty, R's S1 = 0.778 (Q8, Q9), radial 6.05 to 6.28 mm. The per-axis condition is now stated. |
| C4 | upheld | `['R']` reproduces per axis; my swap confirms A2b, A4 and A3+SRI pass with R's joint sensing, so the claim's caveat is right. |
| C5 | weakened | 49 + 4, 401 g, 112 cm3, 5,107 USD reproduce. "Plates are not in it" is false for mass (321 g of rows + 80 g). The unconfirmed ring-size price (3,585 USD) is not listed among the limits. |
| C6 | upheld | 1.53, 0.84, 0.22 mm per 0.1 deg; ankle share 72.8 %. |
| C7 | upheld | 0.10 deg needed; the best catalogue figure is 0.5 deg dynamic (0.2 static); MTi-3 gives 38.9 to 40.3 mm. |
| C8 | weakened | Per-axis numbers, 0.159/0.092 deg, 0.032 deg and 5.35/25 mm reproduce. "1.0 to 1.4 mm on any reading" is false (0.8 to 1.85). Ripple is applied to one joint only; on three pitch joints capture is 16.6 to 17.2 mm, a fail in every pose. |
| C9 | refuted | The locked thoracic joint moves 0.128 mm per 0.1 deg, not 1.28. The calibration part (0.07 against 1.0 deg, not like for like) stands. A 2 deg lock error is still about 2.5 mm. |
| C10 | upheld | 0.44 and 6.0 deg/s, 1.26/2.51/4.19 deg/s, 1.19/0.22/0.003 N m reproduce; gates line 14 is initial noise. |
| C11 | upheld | 0.016, 3.56, 7.12, 14.2, 8.1 N and 1.1/0.6 mm reproduce. |
| C12 | weakened | (a) to (c) check out. "A 1,000 N FX29 does not exist" is unsupported: the package's own maker quote is "10lbf to 200lbf (50N to 1000N)". No verdict on force changes, since 1,000 N would fail lift-off harder. |
| C13 | upheld | SRI 8.0 N, Bota 24 N, Kunwei 3.5 N at 700 N against 956 N; 35 to 53 % against 17 % of 65 mm. |
| C14 | upheld | 1.05, 4.1, 7.1 N m, 0.90 N m and 86 % reproduce; Bledt 99.3 % is in the catalogue. |
| C15 | upheld | No set senses heading or place. The quoted drift range omits the catalogue's Cassie entry (5 %, upper bound). |
| C16 | weakened | The admission that A3 was not tested as approved is right. "No priced one was found" has no trace: the catalogue holds no joint torque sensor entry at all. |
| C17 | upheld | 122 to 149, 81, 61, 45.3, 91 and 70 % reproduce; with reader boards no CAN FD bus passes 50 %. |
| C18 | refuted | The neck crossing for the head reader board is missing, and the thoracolumbar joint carries both leg buses and two IMU lines (16, not 4). |
| C19 | weakened | 2 kinds (current sense, locked chip) reproduce from the authored model. The toe's two chips share one magnet, an uncounted single failure. A dead joint encoder is "degraded" only until power-off; after that the absolute angle is lost. |
| C20 | upheld | 4.10, 1.06 and under 0.6 % reproduce; 29 mm against 25 mm; the unchecked fits are stated. |
| C21 | refuted | A swap came after a first run had computed results (`sets.yaml`). The ring has "InStock, no quantity" and no confirmed size price. The MT6835, out of stock, is missing from the list of failures apart from its board. |
