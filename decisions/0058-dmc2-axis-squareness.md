---
id: adr-0058
status: accepted
date: 2026-12-19
links: [adr-0022, adr-0024]
---
## Context

adr-0022 sets the DMC2 qualification protocol. Its tests check each axis on its own: repeatability, backlash and positional accuracy along X, Y and Z (D5), and spindle tram against the table (D4). No test checks that the three axes are square to each other. An X-Y squareness error moves a hole pattern and turns a drawn rectangle into a parallelogram. A Z squareness error leans every wall cut with the side of a tool. The protocol would only see either one indirectly, through T4's hole pattern and T3's coaxiality.

Joe squared the axes to each other before the machine was moved, a job of several weeks. The move may have disturbed it. The protocol needs a number that says whether that work still holds, so it is measured before it is redone.

Settled with Joe on 2026-12-19 (decision card in the DMC2 planning thread), before any qualification cut, so adr-0022 D2(b) does not yet freeze the protocol.

Tags are as in adr-0008: [design], [source: ...], [source needed], [derived].

## Decision

**D1 Axis squareness joins T0.** adr-0022 D4 gains two rows. They are recorded at the start of every session that runs T1 to T4, like the other T0 checks, and must pass before those tests count.

| Check | Method | Threshold |
|---|---|---|
| X-Y squareness | A 1-2-3 block clamped to the table. Indicator on the spindle's magnetic base, run along one edge of the block in Y and the adjacent edge in X, over 75 mm each. The block is turned 90° and both readings are repeated. The two results are averaged, which cancels the block's own squareness error | ≤ 0.02 mm over 75 mm [design] |
| Z squareness | Indicator run down a vertical face of the block over the Z travel the block gives (up to 75 mm), once with the face square to X and once square to Y. Each is repeated with the block turned 180°, and the two results averaged | ≤ 0.02 mm over 75 mm, in X and in Y [design] |

**D2 The threshold.** 0.02 mm over 75 mm is set directly, as adr-0022 D1 does for the other T0 checks. It is the same figure as the tram row. On a 75 mm hole pattern it uses at most 0.02 mm of T4's ±0.025 mm position band, so it is a ceiling, not a target [design].

**D3 Measure before adjusting.** A failed squareness check is diagnosed under adr-0022 D2(a). The frame is readjusted only when a check fails, not as routine setup.

## Consequences

- adr-0022 D4 has seven checks. adr-0022 gets an Amendments line that points here.
- No instrument is added. The method uses only what adr-0022 D9 lists as already on hand.
- From the first qualification cut on, this threshold is frozen under adr-0022 D2(b).

## Rejected options, and why each one died

- *Record squareness with no threshold.* It would be measured every session and never fail one, so a frame disturbed later would only show up as a T4 failure, with no diagnosis.
- *Leave it out and rely on T4 and T3.* Those catch squareness only through features that also carry positional and setup error, so a failure would not point to the cause.
- *Square the frame again before measuring.* Weeks of barn time spent on work that may still be intact.
