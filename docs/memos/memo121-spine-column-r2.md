STATE: base b1e6367dbfb6 | brief architecture sha256:a65d8252c141, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3884/3956 | dirty no (cloud; fy state ran before this line was written; docs/STATE.md left as main has it)

# Memo 121: the spine column, round 2 (Daedalus dg-006-spine-column-r2)

Prompt: the coordinator's dispatch of 2026-12-14 for Joe's request to send the spine column back to Daedalus with his review of round 1
(memo 118). Daedalus on Fable 5.2 in the cloud, Opus subagents for scripts, sources and drafting, Athena on Sonnet for three rounds.
Branch `claude/project-thread-fb455l`. Ticket `docs/briefs/daedalus/dg-006-spine-column-r2.md` (sha256 cc850d465d2d).

Where things are: the report with the referee's table is `experiments/dg-006-spine-column-r2/report.md`. The spec is
`experiments/dg-006-spine-column-r2/package/spine-design-spec.md`. The side-by-side table is `package/comparison.md`, the bench plan
`package/rig-plan.md`, the 39 numbered claims `package/claims.md`, and the prompt for your PC `package/pc-prompt-signed-gait.md`.

## Decision summary

- **What it means for Freyja.** The spine column is not ready for Hephaestus. No design I compared passes every rule in the ticket as
  written. This round rules two families out, finds the one direction that gives the movement you asked for, and finds the part of that
  direction that does not fit yet. The spec is written, but read it as "the least-bad route and its open holes", not as a build brief.
- **Steel domes (round 1's lead) are out.** A dome rolls on its plate, so the front and back cables change length by different amounts
  and cannot both stay tight. With round 1's pulley the cable tension swings **14.0 kN** and the cable safety factor is **1.56**
  (needed: 4.0). A spring take-up fixes the force and leaves **2.05 deg** of slack, against round 1's 5.2 deg and your target of none.
- **Rubber discs are out once the cables are preloaded.** The squeeze that keeps both cable pairs tight also squashes the discs. The
  disc column nods **8.41 deg** under the hardest load (limit 3.0), or its discs are strained **1.84 times** their limit.
- **A fixed pivot at each level is the direction.** A small milled aluminium dome sitting in a plastic cup, on an aluminium tube through
  the middle of the column. It has **0.000 deg** of slack at a load reversal (round 1: 5.2), nods **0.5 deg** (round 1: 2.0 to 2.4),
  weighs **0.86 kg** (round 1: 0.85), needs no steel, no heat treatment and no grease seal, and leaves a **13 mm** hole down the centre
  for your wiring sheaf, whose length does not change as the spine bends.
- **The hole in it.** Each level needs a springy part beside the pivot to decide how the bend is shared between levels. A urethane ring
  there does not fit at any level: at the top four joints it has **-0.2 to 0.1 mm** of room, and it reaches at best **48 %** of the
  stiffness needed. Without it the good numbers above do not hold. The pivot's seat also pokes through the real bone outline at
  **7 of 9** levels until it is moved 1 to 2.5 mm forward.
- **Printed PETG cannot take the cable squeeze.** Every design needs **1.7 to 4.7 kN** of constant squeeze; PETG holds about
  **0.6 to 1.2 kN** for years. The aluminium centre tube carries it. That is a change from "the print carries the column".
- **Your preload rule, as I wrote it in the ticket, costs a lot.** "No cable ever goes slack in walking" needs **3.7 to 4.7 kN** of
  squeeze. On a fixed pivot a slack cable does not cause lost motion; the spine only gets softer for a moment. "No lost motion" needs
  **2.8 kN**.
- **Nothing damps ground shock.** With the cables tight every design passes **101 to 104 %** of a pelvis shock to the chest. Urethane
  in the column does not help. Damping has to come from the legs, the drives or the mounts.
- **Decisions for you** are the eight questions at the end. In one line: hold the 3D model, let a short third round find a stiffness
  part that fits, reword the preload rule, run one prompt on your PC, and start a cheap bench test of the pivot.
- **What would change the conclusion.** A stiffness part behind the vertebral body that fits (not yet computed). A signed gait run that
  shows a smaller load reversal. Primary sources that move the urethane limits by more than 15 % (the discs fail by 8 to 15 %).
- **How far to trust it.** The referee rerun every main script and got the same numbers: 17 claims upheld, 20 weakened, 0 refuted,
  2 untested. The weak point is sources: none could be read in full from the cloud, so material limits are first cuts.

## Findings

1. **No candidate passes the hard gates as written (C14, C15, C11, C7, C9).** Ranking and every row: `package/comparison.md`.
2. **Crown on plate cannot be preloaded (C11).** Pair mismatch 4.0 mm with the stepped pulley, 0.74 mm profiled, 0.50 mm at best.
   Peak squeeze 11.3 kN. The referee notes the 1.56 cable factor is for the stepped pulley only; the take-up band does not depend on it.
3. **Disc columns (C7, C8, C15).** Unbonded discs exceed strain at 5 of 9 levels. Keyed discs break even at a 20 N m reversal; the gait
   asks 41 to 86 N m.
4. **Bought spherical bearings do not fit (C9).** Thrust types are 32 to 50 mm across; the bone gives 27.0 to 36.5 mm.
5. **Pivot column L2 (C14).** Preload back / front / side 882 / 1300 / 300 N. Squeeze 2782 N standing, 3110 N peak. Nod -0.53 deg,
   walking 0.85 to 0.97 deg (limit 1.0). Cable factor 6.05. Fails as written: the preload rule (a cable goes slack at 57 to 71 N m,
   bound 85.8), pivot fit, end plates (3 mm used, 4.4 mm needed), print bearing at tube mouths and stop pads.
6. **The ring does not fit and the pivot seat misses the outline (C39).** Ring modulus needed at the junction 629 to 7640 MPa; hardest
   urethane listed 207 MPa. Seat margins on the bend axis -2.0 mm at L1/2, -13.5 mm at L5/S1.
7. **PETG (C17, C18).** Round 1 used the wrong property. Compressive yield 22.5 MPa; my long-term limit 2.56 MPa. Stiff columns lose
   343 to 614 N of preload per 0.1 mm of creep or bedding-in.
8. **Twist (C22 to C27).** Joint angle in a junction shaft is 6.1 to 7.6 deg, not the 4.3 I told you. The 15.7 mm U-joint carries 0.6 of
   the torque; the 22.1 mm one carries it but needs 11.5 mm cut from the canal. One twist joint at T9/10 gives 7.1 deg each way with no
   added bearing on a pivot column; it kinks the cables 19.1 deg there. A yaw bearing under the sacrum gives 14.8 deg but no vertebra
   turns: least humanlike.
9. **Wiring (C28).** Centre route: 0.000 mm length change. Canal route: +22.5 / -8.1 mm. A 10 x 25 mm connector fits inside no
   vertebra. A 12 mm sheaf does not pass four levels at a 96 mm bend radius; that is open.
10. **Dynamics (C29, C30).** Shock passes through. Wobble modes sit at 2.7 to 4.0 Hz (pitch, roll) and 0.8 to 1.1 Hz (yaw), near the
    2 Hz step and 1 Hz stride; damping ratio about 0.005 from the column alone. These rest on recalled damping values.
11. **Walking lock (C32).** Three free levels give 12.6 deg of side bend each way; gait needs 8.9.
12. **Round 1's claims (C2).** Of 31: 9 hold, 12 changed, 10 overturned.

## Tolerances and criteria I chose

- Print long-term limit: 1 % creep strain at 10^4 h on a flexural creep law, giving 2.56 MPa at 23 C. Chosen before the results; not
  tuned. It decides every print verdict.
- Least preload on any tendon group: 300 N.
- POM cup long-term pressure limit: 10 MPa, recalled, unsourced.
- Nod bars 3.0 and 1.0 deg and the plus or minus 25 % share are the ticket's.
- Reversal bound: plus and minus the unsigned p95 stride peak, because the gait benchmark has no signed moments.

## My mistakes

- I recommended base yaw for twist and told the writers it ranked second on humanlike movement. It ranks last. The script left the
  base joint out of its error measure; the referee found it in round 2.
- The first lead check recorded the preload rule as passed because a preload had been chosen. It fails as written.
- The ring check ran after the spec was drafted. It should have run in the execute phase.
- Four numbers in my proposal were wrong and were corrected by scripts: lever ratio 0.63 (0.57), swing "about 8 kN" (14.0 kN), a 34 mm
  joint (57 to 76 mm), squeeze 2.4 to 4 kN (3.7 to 4.7).
- An early commit took `docs/STATE.md` from a stale ref; restored in the next commit.
- Sources: every one is a fetch summary. The ticket asked for primary reads and I did not deliver them.
- Left unanswered at the referee cap: the single twist joint's cable factor (about 4.10 against 4.0 by the referee's arithmetic) and
  its drive torque at L2's preload were not scripted.

## Questions for Joe

The first five are memo 118's questions, answered again with this round's results, so this is the only list to answer.

1. **Steel domes or rubber discs as the lead?** Neither. Recommended: the fixed pivot is the direction, and the 3D model waits until a
   stiffness part fits. A short third round scripts that part on the posterior elements (40 to 50 mm of lever behind the body) and the
   moved pivot seat.
2. **Is a curve that changes with load acceptable?** Recommended: yes, with strap stops. The pivot column's worst level is 3.06 deg off
   under load (round 1: 4.7), if its stiffness part exists.
3. **Twist driven at the upper three joints through a shaft?** No longer recommended: no bought joint both fits and carries the torque.
   Recommended, provisionally: one twist joint at T9/10, 7.1 deg each way. The alternative is a yaw bearing under the sacrum: full range,
   least humanlike. Your call on movement against range.
4. **Walking with the bottom three joints free?** Recommended: yes. Cap the gait's trunk twist at about 7 deg each way; the gait model
   asks 12.7 to 13.9 deg, which is 1.7 to 1.9 times what people do.
5. **A second IMU on L1?** Recommended: yes. Not re-examined this round.
6. **Reword the preload rule to "no lost motion at reversal"?** Recommended: yes. It saves 1.4 kN of standing squeeze on the pivot
   column. It is a lever in `docs/levers.md` and is yours to pull.
7. **Run `package/pc-prompt-signed-gait.md` on your PC?** Recommended: yes. It gives the real load reversal in walking and needs the
   Camargo data.
8. **Start the pivot-only bench test (`package/rig-plan.md`)?** Recommended: yes, with a bought ball and a milled or printed cup. It
   measures friction, creep and noise, which no script can.

Also needed before a third round: a way to read the papers in `data/literature` on your PC, or the tables extracted from them.

After your answers: this thread's parent ("Review and complete the spine design") ports what you accept into the Claude Doc.
