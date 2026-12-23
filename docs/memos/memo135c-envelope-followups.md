# Memo 135c: four small fixes after memo 135b

STATE: base d51b839a3278 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4807/4887 | dirty yes

## Decision summary

- **What this is.** Memo 135b's four recommendations, which Joe agreed to on 2026-12-22. No model, sheet, tolerance or geometry value changed.
- **A 0.0 mm gap no longer gets a location** in `spine_diff.json`. Six zero gaps changed, all in the upright pose; the other 374 gaps are unchanged, location included.
- **The big leg build works in slices of 1 million points.** Its peak memory on this PC is 2.9 GB instead of 4.5 GB. All three reports it writes are byte for byte what the old code writes on this PC.
- **`v2_check.json` and `sculpt_attribution.json` are labelled historical** in `data/envelope/README.md`. The files are unchanged.
- **`cloudpickle` 3.1.3 is pinned** in `requirements.txt`. `joblib` needs it, and pip had already installed that version here. That file is an input of every test record, so each PC's next `fy test` runs every file.
- **The nightly test run is off on the secondary PC**, at Joe's request. It started when that PC was switched on, and the primary PC had already run it. To turn it back on: `Enable-ScheduledTask -TaskName "freyja fy test --all (freyja)"`.
- **What would change this.** A leg build on another PC that differs from the old code there. Each point's answer is independent of the others, so none is expected.

## Checks

- **Gap.** A gap counts as zero when it rounds to 0 at the file's own 4 decimals. The smallest other gap in the file is 0.3139 mm. New tests: identical outlines and a 1e-9 mm shift get no location; shifts of 0.5 and 5 mm, and one of 5 mm the other way so the outlines overlap, keep theirs; in the committed file, exactly the zero gaps have none.
- **Leg build.** `leg_R_trial.json` equals the committed file. `trunk_bodies.json` and `arm_bodies.json` each differ from the committed files in two numbers' last bits (1.4e-14 relative at most), and the old code gives the same bits here, so that comes from the PC and not from the slices. The committed ones stay. A new test holds the field bit-identical for one slice, 1000 points and 777 points.

- **Tests.** Every test file passes on the secondary PC, on the tree merged with main at PR 168: 257 files, 4807 passed, 80 skipped, 7 expected failures, none failed. 255 files ran in 3815 s with 2 workers; the 2 others had passed just before, on the same inputs. The spine check that failed in memo 135b passes now. PR 171 was merged in afterwards and only the files it affects ran again.

## Values chosen

- `QUERY_SLICE` = 1,000,000 points: a leg has 15 million. It sets memory, not results.
- `GAP_DECIMALS` = 4: the rounding the file already had.
