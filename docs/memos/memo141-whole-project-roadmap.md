# Memo 141: the roadmap from v1 to the end of the project

STATE: base 9a5d80ba82bc | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4305/4391 | dirty no

## Decision summary

- **What this is.** The roadmap now runs from today's work to the end of the whole project. v1 is one part of it and is still what you see first. Press `w`, or the **Whole project** button, for the larger map; press it again to go back to where you were.
- **The end goal.** *Freyja lives one full year among people on her own: strangers take her for human, and those who know her know her as one continuous person.* It asks for three things at once: a body that passes, a life that runs itself, and someone in there to know.
- **The road there.** v2 makes the body capable (hands, sight, getting up, a human gait). v3 makes it believable (flesh, skin, face). v4 puts the mind in the body for a month in a home. Each waits on the one before. Then comes the year.
- **Brisingamen stands beside v1** and has four pieces of work open today: the requirements, the care rules, and two research reports whose prompts were written in October and never run.

| Number | Now | Before |
|---|---|---|
| Nodes in the default (v1) view | 269 | 269 |
| Ready or expandable in v1 | 25 | 25 |
| Nodes in the whole project | 316 | 269 |
| Brisingamen: leaves and stubs, done | 18, 1 done | not on the roadmap |
| Work open outside v1 | 4 leaves | 0 |

- **Decisions for you:**
  1. *The end goal's wording.* Recommended: keep it, and live with it for a while. It is one title in `roadmap/nodes/rm.freyja.md`.
  2. *What goes in which version.* v2 and v3 are sorted from your notes. **v4 is my addition**, and so is the sense of touch in v3: something has to sit between looking human and living a year alone. Recommended: keep both as drafts. Moving an idea is a one-line edit.
  3. *Where Brisingamen starts.* Recommended: a conversation about the requirements (record 0059), since most of its other work waits on that. The two research reports can run beside it.
- **What would change this.** If Brisingamen starts to take time from v1, it can be parked without touching v1: nothing in v1 waits on it, and a test holds that.

![The whole project, with v1 as one closed node](memo141-assets/whole-project-map.png)

## What was built

| Part | What |
|---|---|
| Nodes | 47 new: the goal, the year trial, v2 (10), v3 (7), v4 (6) and Brisingamen (22). Two edited: v1's `parent`, and one sentence in `rm.v1-mind`. |
| Library | The counts and the frontier stay v1's everywhere they were (`STATUS.md`, `fy state`, the app's home page). `state.json` gains `home` and `whole`, so its schema moves to `roadmap-state/4`. `STATUS.md` gains a last section on the rest of the project. `fy roadmap frontier --all` covers everything. |
| Viewer | The two views, the `w` key, and the button on the page and on the map. v1 is drawn closed in the larger map: open, it would be 269 of the 316 nodes and crowd out the rest. |
| Tests | `tests/test_roadmap_whole.py`: 8 tests, one of which drives the page in a real browser. |

Brisingamen's branches follow the build order in `notebook/cognitive_architecture_first_notes.md`, with the requirements put first:

![Brisingamen's branches](memo141-assets/brisingamen.png)

## Tests

The full run in the cloud: 4305 passed, 2 failed, 84 skipped, 5 expected failures, in 242 files. The two failures are `test_t2_the_top_bar_has_room_for_the_panes` at widths 1100 and 1280 in `tests/test_workbench.py`. They fail the same way on `main` in the cloud, where the fonts are wider than on Windows.

One existing test changed its meaning: `tests/test_ui_home.py` counted the whole tree for the home page's tiles, and now counts v1. The state schema's version is updated in the tests that name it.

## Findings

1. **The top-down map cut off its lowest labels.** An older bug, in v1's map too: the line that leaves room for them had been swallowed by a comment. Fixed, with a test.
2. **Merging this opens four GitHub issues**, one for each open piece of Brisingamen work. New work outside v1 raises an issue as v1's does.
3. **The research reports' file names are fixed by their criteria**: `notebook/cognitive_architecture_deep_research_module_b.md` and `_c.md`, after module A. A report saved under another name will not close its node.

## Choices made without asking

- `rm.bris-research-mind` is done from the start, because module A is already in the repo.
- Two numbers are placeholders until their protocols are written: the month in v4 and the year in the goal.
- The people who judge whether she passes agree beforehand to a study in which some of those they meet may be synthetic, and those who live with her know what she is. That is written into the goal and v3's trial.
- Brisingamen's conversations and memories are not to be kept in this repository; where they go is part of record 0061.
- Decision numbers 0059 to 0063 are reserved by Brisingamen's leaves.

## My own mistakes

- My first draft gave Brisingamen ten branches. The page shows eight and hid the only one with open work, so three became one branch, Growth.
- My first version listed v2's nodes in v1's side panel as waiting on v1. You asked for v1 to stay as it is, so that panel now lists only v1.
