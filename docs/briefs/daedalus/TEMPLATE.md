---
id: dg-NNN-slug              # dg-NNN-<slug>; the file is docs/briefs/daedalus/<id>.md and the branch exp/daedalus-<id>
title: One line in Joe's words
placement: cloud             # cloud, or pc (then placement_reason: one of brief 2 Decision 2's reasons)
daedalus_model: fable
athena_model: opus           # opus by default, sonnet acceptable; never the same as daedalus_model
budget:
  p1_minutes: 60             # P1 wall clock (explore and prune)
  p2p3_minutes: 240          # P2 and P3 wall clock together (execute and the referee loop); `fy agents verdicts` reports budget past it
  usage_share: 0.10          # share of the account's weekly usage this goal may take (estimated from wall clock, brief 2 Decision 8)
  rounds: 4                  # Athena round cap (brief 1 Decision 5)
---

# dg-NNN-slug: title

Written by Joe with the planning thread. Approved by committing it. Daedalus works this goal and nothing else; the gate text below is
never restated, loosened or swapped for an easier problem (`docs/agents/daedalus.md`).

## Objective

One paragraph: what Joe wants to know or have, and what decision it feeds.

## Scorer

How a candidate is scored, or "Daedalus proposes one in P1" (then J1 approves it).

## Promising

The threshold, numeric where possible, at which an approach counts as promising.

## Disproven

The threshold, numeric where possible, at which an approach counts as disproven.

## Frozen

`docs/agents/frozen.md`, plus any additions for this goal. A ticket may add to the standing list, never remove from it.

## Negotiable

The soft decisions Daedalus may cross, each with how a crossing is costed in the report.

## Inputs

The files and records to read first.

## Out of scope

What Daedalus must not work on, even if it looks related. Ideas he spots go in `ideas.md`.
