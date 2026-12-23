# dg-015-hips-spine-base: Athena review 1

Commit under review: ddce12445faf44f1057c4d70aa0064aa76d1cfb6.

## Bottom line

- The load and cable-stage arithmetic reproduces. The fit conclusions do not all hold.
- C1, C2: the package's own `slots.json` shows the AKE90-8 with its plate fitting at 53.3 mm joint rooms under the floor rule `claims.md` declares. The claim quotes the stricter "floor plane" keys.
- C14: `shaftmap.py` leaves out the two best screw forms. With them, the forward-back screw fits (+2.1 mm) under the package's own counting, and the side screw misses by about 3 mm, not 10.1.
- C18: the -0.3 mm is a 4 mm search-step artefact. The motor fits (+0.8 mm).
- Every tangent-screw layout drives the screw box about 19 mm into the shaft wheel. Nothing checks it. `fitlib.check()`, the clearance and mount checker, is never called.
- I did not find a full concept that fits. The side drive still misses in everything I tried, and the hips were never laid out as a mechanism.

## Reruns

Scratch venv (numpy 2.4.6, scipy 1.17.1, Python 3.13). I rebuilt the envelope cache with `fy envelope build`, stopping it after the trunk and leg segments, and built my own room field.

| script | result |
|---|---|
| `spineloads.py`, `hiploads.py`, `cases.py`, `shaftmap.py` | JSON byte-identical |
| `arcsweep.py` | numbers as claimed |
| `refine.py` | tangent-screw printout matches (run hit my 590 s limit before writing); `thigh()` rerun separately, all 9 values identical |
| `roomfield.py` | "floor plane" and "floor none" entries match; **14 "floor perineum" entries of `slots.json` do not** |

The stale `slots.json` entries: at 53.3 mm, RI85 across the body is committed as 8 places (best 1.9) and reruns as 140 (4.6); at 45 mm, 16 (1.9) against 148 (10.8). Regenerate the file.

## Findings

### 1. C1 and C2 use a floor rule the claims do not declare

`claims.md` states: above the hip plane except within 30 mm of the midline. `slots.json`, "joint room radius 53.3, floor perineum":

- AKE90-8 with plate, axis across the body: **67 places, best +4.8 mm** (box x -42..24, y 0, z -108..-60).
- Bare can: 77 places committed, 154 on rerun.

I checked four of these centres with exact distances (2 mm surface sampling, all hip poses): skin +4.6 to +21, column +14 or more, ball +4.75, fall rooms +7 or more. It fits. These are midline places, so they hold one motor, not one per hip; the claim is about one motor. With the 25 mm drum there is still no place (best -7.1 to -8.5).

### 2. The shaft map omits the best forms (C14, and through it C12, C15, C20, C21)

`shaftmap.py` searches the forward-back screw with the motor `out/left/right` only (no `inline`, arc 50 only) and the side screw with arc 45, `out/fore/aft` only. C13 and C12 report the best forms as in line with arcs of 40 and 35 mm. My searches use the same `fe_band`, `side_band` and `room()`, with 53.3 mm joint rooms and the perineum floor:

| drive | shaft (x, z) | other parameters | slack |
|---|---|---|---|
| forward-back, inline, arc 40, motor 80x48 | (-50, -76) | beta 88, y0 0, motor end +1 | **+2.06 mm** |
| forward-back, inline, arc 36 | (-50, -72) | beta 86 | +2.85 mm |
| side, inline, arc 35, motor 80x30 | (-11.9, -45.8) | psi 81.5, end +1, e +1 | -2.9 mm (exact: -3.2) |
| side, inline, arc 30 | (-10, -42) | psi 99, end +1, e -1 | -2.75 mm |
| forward-back, motor beside, arc 40 | (-50, -80) | beta 60, out | -3.5 mm |

The +2.06 layout holds with exact distances: skin +3.2, column +4.0, ball +2.1, floor +2.8, fall rooms +2.6. The shaft is 22 mm below today's pose, close to memo 148's lower pose (-53.3, -70.1). Shaft place is not frozen (the script says so).

Limits of this counterexample:

- It inherits finding 3. With the screw moved axially clear of the wheel (yb 42 instead of 8, not a full redraw: the wheel for the arc and its shaft extension are not drawn) the best I found is -1.1 mm.
- Tendon routing to the moved shaft is not checked (nor by the package).
- On a 4 mm lead it fails loads. See finding 4.

### 3. The tangent screws interfere with their own shaft wheel

`fe_band(slim=True)` puts the screw box (40 x 40) at radius R+4 from the shaft, so its inner face is at R-16 = 24 mm for R 40 (34 mm for R 50). The wheel is 94.8 mm diameter (radius 47.4), spanning y -17..17; the screw spans y -12..28. Signed gap on the package's own -1.4 mm layout: **-18.6 mm** (screw against wheel and bearings). C22 says gaps inside a drive are "not checked"; this is an overlap built into the geometry. C11 to C15 are lower bounds on a drive that cannot be assembled as drawn.

### 4. "On a 4 mm lead" is the only lead tried (C12)

No lead other than 4 mm appears in the package. Reusing `spineloads.score` at 43.2 V, in line (eta 0.9, no belt), 40 mm arc:

| lead | 2 x RO60 lite | 1 x RI85 | 3 x RO60 lite |
|---|---|---|---|
| 4.0 mm | 1.98 | 1.59 | 1.32 |
| 2.5 mm | 1.24 | 0.99 | 0.825 |
| 2.0 mm | **0.991** | 0.94 | 0.66 |

2 x RO60 lite is the 80x48 motor in the fit above; peak 2376 rpm. Rotor inertia moves these by 0.01 or less at this lead. The cost is screw life: at 4395 N everyday force, one year at 200 bends a day needs Ca 6.6 kN, and 4.9 years about 11 kN. I have no sourced rating for a 16 x 2 screw, so whether such a screw lasts is **unsettled**. A check of a catalogue 2 mm lead screw would settle it. The 1 x RI85 in the package's "1.668" does not fit that layout anyway (-9.5 mm at best), and the 2.085 / 1.668 figures include a 0.95 belt that the in-line form does not have (1.98 / 1.59 without).

### 5. C18 is a search-resolution artefact

`refine.thigh()` steps the centre by 4 mm and reports -0.3. Stepping down to 0.25 mm around its best point gives **+0.85 mm** at (3.75, -97, -214.25), joint room 53.3, 25 mm drum. Exact distances: thigh skin +0.82, ball +1.5, knee fall room +148. With the 35.3 mm drum it stays negative.

### 6. Against the ticket as written

- "Hip drives (two motors and their transmission at each hip)": no hip transmission is drawn. The turn and side-swing screws are load rows only.
- "The thigh's row (second hip motor, rotation wheel, rotation motor, knee motor and screw)": only the flexion motor is placed. The known 20.5 mm miss is neither re-tested nor answered.
- "Disproven ... give ... the smallest change to a part, a load or a spec that would close it, in the order Joe would mind least": **no claim does this.** C20 invokes the branch and omits its deliverable.
- Scorer line 3 (5 mm between parts over motion), mounts and "held" were never run: `fitlib.check()` has no caller.
- Approach C's own kill criterion was "no layout within 5 mm of fitting". The forward-back screw at -1.4 mm was not killed by it.
- C20 quotes the side screw's -13.6 mm without saying that form fails loads (35 mm arc in line: 2.41 for one RO60 lite, 1.20 for two). It does say so for the forward-back -1.4.
- Filtered torque basis: flexion-last fails (1.227), so approach B's kill criterion is met on one of the two bases. On the direct basis flexion-first (0.777) beats flexion-last (0.834). At 43.2 V and ratio 3.2 the direct row is 3.15; C17's window discloses this only indirectly.

### 7. Smaller points

- C4 to C6: the wedge boxes over-cover the true arc sector (about 1.4 % in radius, more in width near the hub), so "lower bound" holds only to about 2 mm. The misses are 19 to 26 mm.
- C7: `arcsweep.py` computes only the forward-back stage. The crossed-cable figure depends on the assumed 109 mm minimum centre distance.
- C8: I extended the cable-stage shaft grid to x = 100 (its forward-back optimum sat on the x = 40 edge): -21.5 and -29.0, no improvement.
- C9: the code feeds rated/1.5 to the T_mom row, against its docstring. No row changes for the drives that pass. Rotor inertia is left out of the spine rows; adding it moves the envelope row by 0.005 or less.

## Not checked

Tool room, cable or band life, assembly and service, the Finish page, and figures. I did not read `helper-notes/`.

Disclosure: one `ls /tmp/dg15*` early on listed file names in a directory outside the scratch copy. I opened none of them and used my own room field. Rerun outputs, the venv and the rebuilt cache were removed or restored after the checks.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | refuted | Under the declared perineum floor, `slots.json` has 67 places (+4.8 mm) for the plated AKE90-8 across the body at 53.3 mm; exact check agrees. Holds only under an undeclared "floor plane". Drum half holds. |
| C2 | refuted | Same key error: plated motor has 67 places at 53.3 mm and 74 at 45 mm under the declared rule, not "7 at 45, growing only as rooms shrink". |
| C3 | weakened | Smaller motors do have room; the counts (24, 1264, 316) are floor-plane counts, and the committed perineum counts are stale. |
| C4 | upheld | `cases.json` byte-identical: -25.6 / -22.5 independent of joint room. Lower bound good to about 2 mm; memo 137 shaft pose. |
| C5 | upheld | Rerun identical: -19.5 at 53.3, -18.6 otherwise. |
| C6 | upheld | Rerun identical: -23.9 and -22.4. |
| C7 | upheld | 189.2 to 200.1 crossed, 249.5 to 266.1 uncrossed, against 152.8; forward-back only. |
| C8 | upheld | Rerun identical (-19.2, -19.6); extending x to 100 gives nothing better than -21.5. |
| C9 | upheld | Rows reproduce (0.834, 0.936, 0.997, 1.408, 0.888) at both voltages; inertia does not change the outcome. |
| C10 | upheld | 5884 N, 0.516, 7.7 y, 0.50, D/d 31 recomputed; screw rating rests on a fetch summary, as disclosed. |
| C11 | weakened | Numbers reproduce at memo 137's shaft pose only (-3.5, not -12.8, at shaft (-50, -80) on a 40 mm arc); layout overlaps its own wheel by about 19 mm. |
| C12 | weakened | -1.4 reproduces, but "fit and load do not meet" rests on one lead and one shaft pose: +2.06 mm with 0.991 on a 2 mm lead (screw life unsettled; self-overlap not fixed). |
| C13 | upheld | -13.6 / -10.7 / -10.2 and -14.5 to -15.7 reproduce, at memo 137's shaft pose only. |
| C14 | refuted | Search omits in-line and small-arc forms: forward-back reaches +2.06 (not -4.5), side -2.75 (not -10.1). |
| C15 | weakened | -22.4 reproduces, but "side caps any pair at -13.6" is true only at today's shaft; about -3 elsewhere. The -13.6 form fails loads. |
| C16 | upheld | 938 strides on both bases, assertions pass, peaks and 5.02 rad/s identical. |
| C17 | upheld | 0.834 direct at 48 V, 1.227 filtered, 1.335 model order, windows identical; 3.2 does not close at 43.2 V (3.15). |
| C18 | refuted | -0.3 is the 4 mm search step: finer search gives +0.85 mm at 53.3, confirmed with exact distances. |
| C19 | upheld | 0.755 / 0.826, 0.556 / 0.568, 1.173 reproduce; load rows only, no fit or linkage, as stated. |
| C20 | weakened | No full concept found by me either, but its forward-back and side misses are not the best available, the thigh row and hip transmission were not tried, and the ticket's "smallest change" is missing. |
| C21 | weakened | The plated hip motor and the forward-back screw both fit with 53.3 mm rooms, so the rooms do not decide them; they still matter for the drum stack. |
| C22 | weakened | Omits that the screw overlaps the wheel, that the clearance checker was never run, that the turn and side-swing screws were never fit-checked and that most of the thigh row is absent. |
