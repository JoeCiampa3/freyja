---
id: adr-0050
status: accepted
date: 2026-12-13
links: [adr-0009, adr-0019, adr-0049]
---
## Context

Since Stage 2 the walking loads have been computed at 0.5, 1.4 and 1.6 m/s (Camargo et al. 2021, `walk_treadmill`), and the load envelope
treated 1.4 and 1.6 m/s as sizing speeds, with 0.5 m/s labelled as v1's acceptance speed. 1.6 m/s sets the largest walking demand at the hip,
knee and ankle and in the spine's walking row, so every part sized on it carries that excess.

Joe, 2026-12-13, after memo 117b: keep the 1.6 m/s gait work but retire it from the design envelope, keeping 1.4 m/s as the maximum for the
foreseeable future, because 1.4 m/s is plenty for normal indoor walking and 1.6 m/s constrains the body for little benefit. The change is
logged as pulled in `docs/levers.md` (2026-12-13, v1 performance specs: walking speed). Memo 117c listed what still leans on 1.6 m/s; this
record and memo 117d carry the follow-up.

What 1.6 m/s cost, as the dataset's scaled sagittal 95th percentile (`sim/benchmarks/gait_extract.json`, A_filtered, dataset-direct): at
1.4 m/s against 1.6 m/s, hip 66.7 against 78.9 N m (-15 %), knee 67.1 against 80.4 (-17 %), ankle 127.4 against 133.7 (-5 %); the spine's
walking flexion row 84.5 against 108.0 N m (counter_rotate, record 0049).

## Decision

**D1. 1.4 m/s is v1's fastest design walk.** It is the only walking sizing speed. 1.6 m/s leaves the design envelope; 0.5 m/s stays v1's
acceptance speed (Stage 2f), unchanged.

**D2. 1.6 m/s is kept as a reference.** The gait spec keeps all three speeds and every 1.6 m/s run and statistic stays computed. In
`sim/runs/ENVELOPE.md` each 1.6 m/s row and finding carries the label `reference speed, not for sizing` (`runs_report.GAIT_REFERENCE_SPEEDS`),
as the 0.5 m/s rows carry theirs. The band applies at 1.6 m/s as at a sizing speed: rows are dropped where no method meets it. Method
baselines (`gait.baseline_methods`) are unchanged: 1.6 m/s still counts toward choosing a baseline method, which only judges agreement with
the dataset and sizes nothing. The load case `lc.walk-1p6` stays, proposed, as a reference case.

**D3. Amends adr-0019 D3, legs.** The leg stiffness load is the 95th percentile walking load at the 1.4 m/s sizing speed, not at 1.6 m/s.
The 1 mm per member and 2 mm at the ankle joint centre, and their advisory status, are unchanged.

**D4. Records that read walking loads take 1.4 m/s.** A load basis that cites 1.6 m/s as a sizing or recurring case re-reads it at 1.4 m/s
when it is next reviewed: records 0010 (hip, PR 103), 0003 and 0014 (knee, PR 102) and 0016 (ankle, PR 104), all proposed on their own
branches. Record 0049 already sizes walking at 1.4 m/s and keeps 1.6 m/s as a reference line. Record 0005 (PR 100) is superseded on loads by
0049. Reports and diagnostics that default to both speeds (`gait_diag.py`, `gait_force_report.py`, `retarget_report.py`) need nothing.

## Consequences

- Walking demand at the legs drops by the numbers above; the knee gains most. Leg actuators are not chosen here (Harmonia fit-outs).
- Brisk walking above 1.4 m/s is not designed for. A v1 that walks faster than 1.4 m/s does so outside the envelope, as running already is.
- For heat and duty, 1.4 m/s is the ceiling, not the everyday pace: a thermal check should take the everyday pace (about 1.1 to 1.2 m/s for
  adults indoors) as its duty and 1.4 m/s as its peak. That is a suggestion for the sizing work, not a rule of this record.
- Raising the speed again is a new record: the 1.6 m/s rows are on file, so the cost is known without a rerun.

## Rejected options, and why each one died

- *Delete the 1.6 m/s runs and rows.* They are the reference for what a faster walk would cost, they cost nothing to keep, and the gait
  pipeline's agreement checks use them.
- *Stop 1.6 m/s from counting toward method baselines.* It would change the gait verdicts' basis, which needs a PC gait run, for no change in
  any load: the baseline judges agreement with the dataset, not demand.
- *Leave adr-0019's stiffness load at 1.6 m/s.* It would size leg stiffness on a speed v1 no longer designs for.
