STATE: base cb71ca9edb5c | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3858/3931 | dirty no (cloud, 2 workers; the memo's own changes staged)

# Memo 117: bending, not walking, sets the spine's loads; a pitch-holding walking mode is ready for one PC run

No brief. Joe asked (project thread "Rerun and lock the spine loads", 2026-12-13) to rerun the spine's three load numbers and lock them, and
asked whether deep bending could need more torque than walking. On the card he chose the bending speeds: **brisk, 1 s with empty hands, and
calm, 2 s reaching with 1 kg in each hand**. Cloud, Opus. Branch `claude/project-thread-nbsigc`, on main at cb71ca9 (after PR 118).

## Decision summary

- **What it means for Freyja.** Bending sets every spine axis, not walking. Holding and moving the trunk toward its limits, with or without
  something in the hands, asks more than walking does on forward/back bend, side bend and twist alike.
- **Forward/back bend: 142.7 N m** (calm 2 s bend to horizontal with 1 kg per hand). Walking today: 108.0 N m (95th percentile, 1.6 m/s);
  record 0005 said 120.8. Brisk empty bend 128.3; just holding horizontal empty 92.7.
- **Side bend: 60 to 66 N m** (holding at the limit with an arm out with 1 kg: 65.6; moves 60.1 / 62.8). Walking 24 to 38; record 0005 said 38.
- **Twist: about 17 N m**, from the arms' weight off the spine's axis when side-bent and reaching (16.3 hold, 16.9 move). Twisting itself is
  tiny (1.7 N m brisk). Walking 0.7 to 2.4; record 0005 said 5.4.
- **The junction (T12/L1) carries 88 N m** in the payload hold: a structure load for the column above the lumbar spine.
- **Walking with the trunk held upright** (the new `hold_pitch` mode, record 0005's open question) needs the Camargo data: one short PC run,
  prompt in `/mnt/project-files/spine-loads/pc-prompt.md`. It cannot change which case governs flexion now; it only sets walking's own row.
- **Decisions for Joe** (my recommendation first):
  1. Count the 1 kg payload poses for sizing: **yes** (they add 30 N m to flexion; without them flexion is 128.3, set by the brisk bend).
  2. The combined extreme poses (full lean, side bend and twist at once): **a check only, not sized** (they add at most 12 %).
  3. Bends and holds count as **recurring** (many a day), so adr-0009 puts its 1.5 factor on them: **yes**. This is the biggest lever on
     flexion (214 N m of repeated rating against 162 from walking).
  4. Record 0049 (new, proposed) becomes the spine load basis, and record 0005 keeps only the walking-mode choice: **yes**.
- **What would change this.** A heavier design payload than 1 kg per hand, a faster bend than 1 s, or Joe ruling that bending with a payload
  is rare (then flexion falls back toward walking and the brisk empty bend).

## Findings

### 1. Bending governs flexion by about 30 %

Static holds (the pelvis prescribed, inverse dynamics, contacts off), lumbosacral flexion moment, N m, by added trunk lean (the
lumbosacral joint takes 69.9/90 of the lean, the pelvis turns about the hips by the rest; horizontal at 90):

| lean, deg | -40 (ext.) | 0 | 30 | 60 | 90 |
|---|---|---|---|---|---|
| arms hanging | 54.3 | 8.6 | 54.3 | 85.1 | 92.7 |
| reaching, 1 kg each hand | 32.9 | 34.9 | 84.2 | 117.4 | 125.0 |

Moves (minimum jerk, upright to horizontal and back): brisk 1 s empty **128.3** (static part 93.3, so inertia adds 35); calm 2 s with
payload **142.7** (static part 126.1). Peak flexion speed 2.29 rad/s (brisk). Walking at 1.6 m/s, counter_rotate, design stance: p95
108.0, max 149.4 (`sim/benchmarks/gait_extract.json`, memo 113b's runs). So bending's designed peak is above walking's 95th percentile
and just below walking's worst stride.

### 2. Side bend is set by bending, 1.6 to 2.8 times walking

Hold at the 36.3 degree limit: 48.3 empty, 60.1 reaching with payload, **65.6** with the right arm out to the side holding 1 kg. Moves:
brisk 60.1 (static 48.3), calm 62.8. Walking at 1.6 m/s: 23.7 counter_rotate, 38.2 first_harmonic (max 82.6, one stride). Side bend while
bent horizontal is small (4 to 16 N m): there the lateral hinge's axis is vertical.

### 3. Twist is small, but not 1 N m

The twist hinge carries gravity only when the arms' weight sits off the spine's long axis: side-bent and reaching forward with the payload
gives **16.3** N m held and 16.9 in the calm move; the arm out to the side, bent forward, 14.0. A brisk empty twist is 1.7 N m, and twisting
while bent horizontal is 9.9 empty, 4.4 with payload (calm). Walking: 0.7 counter_rotate, 2.4 first_harmonic. My first hand estimate on the
thread (40+ N m when bent and leaning) was wrong, and I said so there: in that pose gravity loads the flexion hinge.

### 4. Combined corners add little

Full lean, full side bend and full twist together: flexion 125.2 (+0.1 %), side bend 73.8 (+12 %), twist 18.0 (+11 %). I recommend they stay
a check.

### 5. The thoracolumbar junction

Flexion at T12/L1 (the model's free thoracolumbar joint): 87.8 N m held, reaching with payload at 75 degrees lean; 57.7 empty at
horizontal; walking 73.6 p95. Side bend 44.0 (arm out, held). For `rm.v1-torso-structure` and the junction zone of Joe's spine design.

### 6. The pitch-holding walking mode

`sim/scripts/retarget.py` has a fourth trunk mode, `hold_pitch`: the three lumbosacral hinges hold the trunk at its stride-mean pitch with no
roll or yaw (the exact Y-X-Z decomposition, three joints for three degrees of freedom). Tested on synthetic strides
(`tests/test_retarget_hold_pitch.py`): every trunk body keeps one world orientation to 1e-9 rad with and without a pelvis frame offset, it
holds the stride mean of counter_rotate's swinging trunk, its rates integrate back to its positions, and flipping its sign breaks it. No
gait spec, record or envelope row uses it; only `spine_loads.py gait` does. A synthetic stride run through the whole gait task path works
(the real run needs the arrays).

## Method

`sim/scripts/spine_loads.py`: `articulation` (cloud, about 10 s) writes `sim/benchmarks/spine_articulation.json`; `gait` (PC, the
processed Camargo arrays) writes `sim/benchmarks/spine_gait.json` for counter_rotate, first_harmonic median and hold_pitch on every
subject-stride at 0.5, 1.4 and 1.6 m/s. Holds: 216 cases (8 leans × 3 side bends × 3 twists × 3 arm poses). Moves: 6 moves, each way, at
both speeds, 201 frames each. Payload: 1.0 kg point mass at each hand's centre of mass (record 0008's convention), in a model copy.

Checks (`tests/test_spine_loads.py`, 26 tests): the poses (standing at zero; lumbosacral flexion at its limit when horizontal; the hips'
midpoint fixed; the trunk inclines by exactly the lean); rates and accelerations against finite differences; every hold torque equal to an
independent weight-times-lever sum over the carried bodies (to 1e-9 N m, payload included); mirrored side bends mirror (to 0.2 N m: the
model's own lateral asymmetry is 0.08 N m standing); moves exceed their static part; the tracked file equals a fresh build to 0.002 N m.

**Tolerances I chose.** 0.002 N m for the tracked file (one unit in the third decimal written: platform float noise, not a result); 0.2 N m
on the mirror check (measured asymmetry 0.08 to 0.01 N m). None tunes a result.

**Choices I made that Joe may want to change.** Lean split in proportion (lumbosacral 77.7 %, hips 22.3 %): the static moment does not
depend on it, the inertia a little. Reaching is 90 degrees forward of hanging in the world, so the bent-over reach has the arms overhead
relative to the trunk, clipped at the shoulder's 172 degrees. The side reach is 90 degrees of abduction relative to the trunk. Moves go from
upright to the limit, like the elbow's 90 degree stroke, not limit to limit.

## Tests

Cloud `fy test` from a clone with no usable records (the shared records predate the current record format: `self` missing, so none was adopted): 222 files, 3843 passed, 6 failed, 83 skipped, 4 xfailed, 4787 s on 2 workers. The 6 reds were the environment, not this change: 4 needed the envelope cache (`fy envelope cache pull`, envelope-cache-4d0cae31273a, then green) and 2 (`test_ui_library`) list tracked decisions, so they failed until record 0049 was staged. The rerun: 39 files, 676 passed, 0 failed; 183 files reused. The cloud machine restarted twice mid-run and lost the first two attempts.

## Mistakes

- My hand estimate of twist on the thread was wrong by more than a factor of two (40+ against 17 N m); corrected there.
- I wrote the module before its tests (CLAUDE.md rule 1 asks the reverse); `hold_pitch` was test-first. The tests were run and pass.

## Questions for Joe

The four decisions above. Also: should the hip's bending rows (it carries the whole trunk in a forward bend) get the same treatment in a
later pass?
