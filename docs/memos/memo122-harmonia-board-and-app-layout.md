STATE: base 71eb7c85e5e5 | brief architecture sha256:a65d8252c141, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3894/3966 | dirty no

# Memo 122: the Harmonia board on one screen, and a first pass at the app edit list

Thread "Rework the Harmonia tab and app layout", branch `claude/project-thread-svw9xm`, base main 4eeddca. Joe's request (2026-12-14,
before bed): overhaul the Harmonia front page and take a first pass at his thread-viewer edit list; act on judgement overnight and note it
here. His calls at the start: his screen is 32 in 4K at 150 % (about 2560 CSS px wide); body tab fixes are drawing only, never the data.

## Decision summary

- **What changed for Freyja.** Nothing in the model, the sheet, the ledgers or any result. This is the app only: every number on every
  page is the number it showed before. Seven changes, one commit each, every one with a browser test.
- **Harmonia.** Opening the tab now shows a table of the top 10 body plans (5 to all on `+`/`−`) that fits a 2560 px screen with no
  sideways scroll. Each fill is a percentage inside a cell shaded within its band: light green is roomy, dark green is close to the 75 %
  line, then amber to 85 %, then red. The small clear/tight/full lines Joe liked stay as a hairline under each number. A body figure on
  the left ranks the plans by the segment you click (`w` flips best and worst) and lists that segment's distinct contents, each of which
  filters the table. "What decides the ranking" and the fit-outs sit side by side under the table. `p` opens the chosen plan full width.
- **Home** has a third column on a wide screen: what Hephaestus, Daedalus, Athena and Heimdall are doing, each linking into the Agents tab.
- **Library**: a record now fills the screen: contents on the left, the text at 120 characters (was 72), cited-by on the right.
- **Roadmap**: the map no longer covers the tab bar, and the bar has Agents and Harmonia.
- **Black theme**: the theme button now cycles system, light, dark, black. The roadmap page follows the app's choice.
- **Keys**: `1`…`9` are the tabs in order, and `g` plus a letter does the same (`g a` Agents, `g m` Harmonia, `g o` Tools).
- **Body tab**: the dark bands across segments are gone (66 of 164 cut-plane ray ends were mislabelled skin and are now drawn as skin);
  the toes no longer stick out past the feet; the face below the nose is drawn closed, dotted where the rays never reached it.
- **Decisions for Joe** (each already done my way; one word undoes it): (1) keep the shading palette and its legend (recommended);
  (2) keep `g m` for Harmonia and the digit keys (recommended); (3) keep 120-character reading on wide screens (recommended; 100 is the
  alternative if lines feel long); (4) whether to fix the body data defects below in the characterization, which is a data change and
  yours to order (recommended: the head's anterior ray first).
- **What would change this:** a review on Joe's own screen. Everything was checked at 2560 x 1440 in headless Chrome, not on his monitor.

## Findings

1. **The face is not missing; its rays are.** In `head_neck`, stations 13 to 18 (126 to 76 mm above the neck plane, below the nose) the
   anterior ray stops 29 to 46 mm in front of the section centre while the two 45° rays beside it reach 66 to 92 mm. The ray meets an
   inner surface first. Station 19's centre also jumps 81 mm forward into the chin (x 17, 98, then 31 mm at stations 18 to 20). The drawing now puts those six ends on
   the chord of their neighbours and draws them dotted, so the face reads closed but is not passed off as skin. The real fix is in the
   characterization (more rays at the head, or the last crossing instead of the first): your call.
2. **Lumpy, uneven breasts are the section centre jumping sides.** The thorax sections' centre (the largest inscribed circle) swings
   between y = +43 and −40 mm from one 10 mm station to the next (stations 16 to 19); the eight rays from an off-centre point sample the
   two breasts at different angles. Same in the pelvis (y −50 to +52 mm). Drawing cannot fix it without inventing skin. A data fix would
   put the trunk's ray origin on the midline (y = 0). Not done; your call.
3. **Hands are eight rays per section** (18 sections). Fingers cannot be resolved at that sampling. Data limit, not drawn differently.
4. **The broken-looking joins were cut-plane arcs drawn as bright dotted rings with no surface.** The rings of neighbouring segments
   already meet (0 to 6 mm between end-ring centres at neck, waist, knee, ankle, elbow, wrist). The cut-plane arcs are now dimmer (opacity
   0.5 to 0.3) and get a faint surface of their own (0.03 against skin's 0.085), so a segment reads closed.
5. **The console's "computed radius is NaN" came from an error bar stated as "unstated"** in `data/characterization/upper_arm.json`
   (the shoulder frame): the page made a sphere of radius "unstated"/1000. Bars that are not numbers are no longer drawn.
6. **Two testkit gaps, for the loose-ends bundle.** `fy test` writes its records only when the whole run ends (`runner.py`,
   `deps.save` after `_run`), so a stopped container loses every finished file; saving each file's record as it finishes would fix it.
   And a cloud clone with an old local envelope cache gets 31 reds in 15 files ("the cache was built from inputs 6d12bde747a3, the ledger
   from 1fc6d23c4c8f") that look like real failures; a clean clone skips the same tests. `fy envelope cache pull` cleared all 31.

## Tolerances and rules I chose

- **Mislabelled ends: 5 mm.** A cut-plane end between two skin ends of the same ray at the neighbouring stations, within 5 mm of their
  mean, is drawn as skin. 5 mm is half the 10 mm station spacing. On today's ledgers it falls in the gap of the deviations: 66 isolated
  ends are at 4.3 mm or less, the next is 6.9 mm, the largest 42 mm (the arm boundary in the thorax, a real cut). 66 of 164 cut-plane ends
  are drawn as skin; the other 98 stay dotted. This is the ~4 % mislabel memo 63 names.
- **Short rays: 10 mm and 0.6.** A skin end more than 10 mm inside the chord of its two section neighbours and shorter than 0.6 of both is
  drawn on the chord, dotted. I chose both after looking at the head, so they are fitted to it: they flag exactly the six head rays and
  nothing else on any ledger. A future ledger with a real concavity that deep would be drawn closed; the dotting still marks it.
- **Harmonia shading:** each band's shade runs linearly from its light to its dark end across the band (clear 0 to 75 %, tight 75 to 85 %,
  over 85 to 120 %, darkest past 120 %), the lines from `bodyplan/policy`. Text turns white when the cell's luminance is under 0.32.
- **Wide-screen breakpoints:** 1800 px for the home's third column and the library's contents column; 1700 px for the Harmonia panels side
  by side; 1500 px for the plan page's summary column.

## Details

- `tools/ui/harmoniaview.py` serves two more things from `level0.json`, computing nothing: `configs[seg]` (each segment's distinct
  contents with their stored numbers and how many plans use each) and each plan's `pick` (its index into them). The table's choice columns
  show only the choices that differ among the rows shown; the rest are one line above the table.
- The plan page (`p`, or a row's number) lays out a figure, the choices, a one-line-per-segment summary, and the segment cards in a grid
  across the screen; `p`, `b` or `Esc` go back with the plan still drawn. Fit-out and split pages put tenants and plans side by side.
- Home reads `/api/ui/agents` (Athena's verdict counts and the models are new fields there) and the five newest memos from `/api/ui/home`.
- A tab key is no page's key: `g b` on a Harmonia plan goes to Body (before, `b` would also have fired the page's "back to board"), and
  a focused control that takes a key keeps it (the body view's own `3`).
- The roadmap page's black theme uses the same values as the app's; the tag palette's 3:1 contrast floor holds on black because black is
  darker than the dark theme's background it was checked against.

## Tests

Every item was tested in a worktree holding exactly that commit's tree, cloud box, 4 CPUs, 3 files at a time. New browser tests were
watched failing before the code that passes them.

| Commit | What | `fy test` ran | reused | result | time |
|---|---|---|---|---|---|
| a9aa0f3b | Harmonia board | 222 files | 0 (records older than the base) | 3855 passed, 22 failed, 9 error, 72 skipped, 5 xfailed | 2898 s |
| 4a9bb5e3 | Home agents column | 61 files | 2955 tests in 161 files | 1000 passed, 5 skipped, 4 xfailed, 0 failed | 1220 s |
| 6b80735a | Library wide | 35 files | 3349 in 187 | 615 passed, 1 skipped, 0 failed | 84 s |
| 307389d9 | Roadmap map below the bar | 36 files | 3376 in 186 | 588 passed, 2 skipped, 0 failed | 91 s |
| aa45e0f7 | Black theme | 39 files | 3323 in 183 | 643 passed, 2 skipped, 0 failed | 93 s |
| b22c4feb | Tab keys | 41 files | 3293 in 181 | 675 passed, 2 skipped, 0 failed | 94 s |
| 71eb7c85 | Body drawing | 32 files | 3380 in 190 | 590 passed, 1 skipped, 0 failed | 88 s |

The 31 reds of the first run are all in 15 envelope, shoulder and fall-room files, none of which reads a file this branch changes
(checked in their recorded read sets: 21 to 487 files each, no `tools/ui`, `bodyplan` or changed test file). They came from the box's
stale local envelope cache (finding 6). With the published cache `envelope-cache-a7afe1727753` pulled, all 15 passed on the next run.
`fy state` on 71eb7c85 (main clone, same cache): ran 11 files, reused 3762 tests in 211 files, 209 passed, 0 failed, 657 s;
tests 3894/3966 (the other 72 are skips and xfails). The memo's own commit runs `fy test` once more
(its numbers are in that commit's message).

`docs/STATE.md` is left as main has it (the coordinator asked, because memo 121 runs in parallel); `fy state`'s rewrite was not committed.

## My mistakes

- `tests/test_bodyplan_wholebody.py` asserted that the served plans carry no `pick` (memo 110). The new keyed `pick` broke it; I changed
  the assertion to the keyed form. That test is mine from memo 110, and the intent (plans served expanded, not as stored indices) holds.
- A Python edit swallowed the rest of a line in `body.js` behind a comment; the syntax check caught it before any commit.
- I started the first full test run in the background and ended my turn. The cloud box stops background processes a few minutes after a
  turn ends, so the run died at 06:16Z with its two 25-minute files done, and `fy test` keeps no record until a whole run ends: all of it
  ran again from 07:17Z. About an hour lost. The later runs were watched from inside the turn.
- That first run used this box's own envelope cache (built 2026-12-10), which no longer matches the ledgers, so 15 envelope and shoulder
  files went red. I should have checked `fy envelope cache key` before starting; the published cache fixed them on the next run.

## Questions for Joe

1. Does the board read right on your monitor: ten rows, no sideways scroll, panels beside each other without scrolling far?
2. The four decisions in the summary.
3. Order a characterization fix for the face rays or the trunk centre? Both change data analyses read, so I did not touch them.
