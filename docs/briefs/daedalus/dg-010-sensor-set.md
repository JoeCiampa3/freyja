---
id: dg-010-sensor-set
title: Which sensors Freyja v1 needs, where, and how big they are
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 45
  p2p3_minutes: 180
  usage_share: 0.10
  rounds: 3
---

# dg-010-sensor-set

Memo 139. Roadmap node `rm.v1-sensor-set`.

## Objective
Two products. First, a draft `decisions/0027-sensor-set.md`, status `proposed`: what the balance controller and the v1 walking test must measure, with which sensors, at what resolution and rate. Second, the living sensor list Joe asked for on 2026-12-19: every sensor, its coarse place (for example "spine"), approximate mass and volume, so Harmonia can make room. Sensors should be buyable singly now.

## Scorer
Daedalus proposes one in P1. It must cover: enough information to estimate the whole body's state while standing and walking, what happens when one sensor fails, wiring and bus load, mass, volume, price, and availability.

## Promising
A set where every quantity the controller prototype reads as perfect simulator state is measured or estimated by a named sensor, with a sourced error figure.

## Disproven
A quantity the controller needs that no affordable sensor gives: name it and say what the controller must do without it.

## Frozen
`docs/agents/frozen.md`; a second IMU on L1 (Joe).

## Negotiable
Sensor makes, count, foot sensing method, bus.

## Inputs
The controller branch `claude/project-thread-qbsaf1` (PR 147, read only) for what the controller reads, roadmap nodes `rm.v1-sensor-set`, `rm.v1-sensor-models`, `rm.v1-state-estimation` and `rm.v1-control-interface`, the actuator catalogue for the encoders already inside the motors, and the compute choice in project memory `supplier-questions.md`. Current prices and stock need a web search; mark each with its date.

## Out of scope
Writing an estimator, touching controller files, buying anything, hand and skin touch sensing beyond a one-paragraph placeholder, and changes to Harmonia files: put the list in the package ready to copy in.

## Running it
Follow `docs/agents/daedalus.md` and `/mnt/project-files/holiday-window/00-overnight-rules.md`. Joe's standing rule of 2026-12-09 applies: answer J1 yourself and record the reasoning; no card to Joe mid-run; he reviews only the final product. Copy this ticket verbatim to `docs/briefs/daedalus/` on your branch and commit it first. Lessons from earlier runs: use scripts, not hand estimates; check physical fit on the real outline early; vendor any code from another goal's directory before Athena's first round; mark anything read only through a fetch summary as `fetch-summary`; maker sites are often blocked in the cloud, so use `data/maker-extracts/`, `data/literature-extracts/` and `catalog/` first.
