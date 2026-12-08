---
id: dg-000-toy
title: Largest cylinder in the upper arm (toy goal for the referee loop)
placement: cloud
daedalus_model: opus         # [design] brief 2 Decision 5 names Fable; the toy's thread runs on Opus 5.5 and cannot switch itself, so Athena takes Sonnet (never Daedalus's model)
athena_model: sonnet
budget:
  p1_minutes: 30
  p2p3_minutes: 120
  usage_share: 0.02
  rounds: 3
---

# dg-000-toy: largest cylinder in the upper arm

Written by Code from `docs/briefs/daedalus/TEMPLATE.md` under agent team brief 2, T7 (brief 1, T8). A toy: its purpose is to prove the
lane, the package builder, the referee loop and its stop rule on a problem whose answer can be checked independently.

## Objective

Find the right circular cylinder (radius r, length L, and pose: centre and axis direction) of the largest volume pi r^2 L that fits inside
the right upper arm's body envelope at shell thickness **t = 5 mm**, as the clearance oracle judges it. Report r, L, the pose, the volume
and the oracle's margin.

## Scorer

A candidate is feasible when `tools/envelope/oracle.clearance` on the upper-arm segment (`data/envelope/cache/upper_arm_R.npz`, the
cache `fy envelope cache pull` restores) with `required_mm = 5` returns `feasible: true`: skin margin at least 5 mm everywhere on the
sampled surface and no slab overrun. Skin only: no component registry (`fy envelope check --no-occupied`). The score of a feasible
candidate is its volume pi r^2 L in cubic millimetres; an infeasible candidate scores nothing. Poses are in the oracle's segment frame
(`docs/schemas/envelope-oracle.md`).

## Promising

A feasible cylinder whose volume is within 5% of the best a brute-force search over the same parameters finds.

## Disproven

An approach that cannot produce a feasible cylinder of at least 50% of the best volume found by any approach.

## Frozen

`docs/agents/frozen.md`. For this goal also: t = 5 mm (adr-0007 D4's default); the segment, its cache and the oracle as committed;
the shape is a plain cylinder (no capsule, no box).

## Negotiable

None.

## Inputs

`docs/schemas/envelope-oracle.md`; `tools/envelope/oracle.py`, `field.py`; `data/envelope/upper_arm_R.yaml` (the segment's frame and
inner volumes); the cache `data/envelope/cache/upper_arm_R.npz`.

## Out of scope

Components, the CAD registry, joint unions, ROM, any other segment, any other shape.
