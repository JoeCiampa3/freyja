# dg-003-trunk: response to Athena's review 3 (the last round; `fy agents verdicts` says stop on the cap)

Review 3, by its verdict table: 24 upheld, 3 weakened (C25, C26, C28), 1 untested (C19), 0 refuted. All four are accepted. The package is not changed
after this review; what each verdict does to the report and the proposed records is below.

## C25 and C26: the two answers contradict each other. Accepted; the records are written to her objection.

Her point: A1 says v1 walks in `counter_rotate`, in which the flexion hinge carries 120.0 N m p95; A2 sizes the flexion hinge on 62.9 N m from a
pitch-holding mode v1 does not have. Hardware sized by A2 would run at 1.9 times its sizing row in the mode A1 picks. She is right, and I wrote both
claims without putting them side by side.

Resolution carried into the report and into proposed record 0005, which do not repeat the contradiction:

- The walking mode and the sizing mode are the same mode, hinge by hinge. As the envelope stands (three frozen modes), that is `counter_rotate` for
  walking with the `first_harmonic` reference as the human-like margin on the lateral and axial hinges: 120.8 / 38.0 / 5.4 N m. That is the sizing row
  the record proposes **today**. It is what C26 called the fallback.
- The 62.9 N m flexion row is reported as a finding, not a sizing row: holding the trunk's pitch with the flexion hinge would take the row from 120 to
  55 to 63 N m, a model result with no independent check. The record names the trigger that would move both the walking mode and the flexion sizing
  row together: a pitch-holding mode added to `sim/scripts/retarget.py` by a builder brief, rerun on the Camargo strides, with its row in the extract.
- Her remark that the sizing row was a maximum over three differently built modes: accepted for the pitch-holding rows. The frozen-mode row above has
  the same shape (flexion and lateral from `first_harmonic`, which is counter_rotate's flexion to 0.8 N m), but it is one pipeline mode, not a hybrid.
- Rigid's rejection resting on a [design] default: the thermal row (0.74 against 0.14 on the lateral hinge) does not use that default, and the record
  leads with it. The ticket's own threshold does not separate the modes; the report says so in its first lines.

## C19: untested in all three rounds

No referee has read the Sibson table. It stays in the report as the author's reading, flagged, and neither record rests a decision on it: 0005 cites
it only as context for the flexion mismatch. Joe or anyone with a browser can settle it in a minute (Table 4 of doi 10.1038/s41598-023-50652-w).

## C28: the hand-over's "mesh frame" and the untested import

Accepted. The ticket's wording was mine and loose. What exists: the cache frame and the workbench frame. What does not: raw MakeHuman coordinates and
any import into Fusion. `handover.py`'s section step needs `contourpy` (it is in the repo's `.venv` through matplotlib; her system Python lacked it),
so she could not regenerate the outlines; the committed ones are mine alone. The memo says the hand-over is untested by its consumer and that the
first Fusion session is the test.

## Her summary line

Her hand-back message said five weakened; her table has three. The table is the record.
