---
id: dg-011-cfrp-method
title: How we prove a carbon-fibre part is strong enough
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 45
  p2p3_minutes: 180
  usage_share: 0.10
  rounds: 3
---

# dg-011-cfrp-method

Memo 140. Roadmap node `rm.v1-cfrp-method`.

## Objective
Record 0019 says carbon fibre needs its own strength and fatigue method before any part uses it. Write that method as a draft amendment to adr-0019: where the allowable stresses come from, the failure criterion, the fatigue basis, how a laminate check enters an FEA result, and the separate basis forged carbon needs, since it is nearly isotropic with more scatter. It decides which properties Joe's test coupons must measure, so finish with a short coupon plan.

## Scorer
Daedalus proposes one in P1. It must cover: conservative against published test data, usable by one person with hobby layup quality, and cheap to test.

## Promising
The method, run by script on at least three published laminate cases and one forged-carbon case, predicts failure on the safe side without being more than about twice too conservative `[design]`.

## Disproven
No method meets that with obtainable data. Say which data is missing and what coupon would supply it.

## Frozen
`docs/agents/frozen.md`; adr-0019's safety factors for metals; Joe's in-house rule.

## Negotiable
Failure criterion, knock-down factors, coupon types and count.

## Inputs
Records 0019, 0006, 0021 and 0022, roadmap nodes under `rm.v1-composites-qualified` and `rm.v1-forged-carbon-qualified`, and any material stock entries in the repo. Primary sources for every allowable.

## Out of scope
Designing a part, running FEA on Freyja's parts, buying material, editing adr-0019 itself.

## Running it
Follow `docs/agents/daedalus.md` and `/mnt/project-files/holiday-window/00-overnight-rules.md`. Joe's standing rule of 2026-12-09 applies: answer J1 yourself and record the reasoning; no card to Joe mid-run; he reviews only the final product. Copy this ticket verbatim to `docs/briefs/daedalus/` on your branch and commit it first. Lessons from earlier runs: use scripts, not hand estimates; check physical fit on the real outline early; vendor any code from another goal's directory before Athena's first round; mark anything read only through a fetch summary as `fetch-summary`; maker sites are often blocked in the cloud, so use `data/maker-extracts/`, `data/literature-extracts/` and `catalog/` first.
