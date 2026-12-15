---
schema: roadmap-node/2
id: rm.v1-walk-load-basis
title: "Walking load basis recorded: the controller's walking loads accepted as the v1 sizing basis for every joint, with the statistic per joint, the stride count and how it agrees with record 0049 for the spine"
short: Walk load basis
parent: rm.v1-ariadne-walk-loads
blocked_by: [rm.v1-controller-walk-loads]
estimate_days: 0.5
tags: ["region:whole-body", "phase:spec"]
done_when:
  type: decision
  record: decisions/0054-walk-load-basis.md
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). Replaces rm.v1-stage2-closed and rm.v1-knee-load-basis (method A or dataset-direct; 95th percentile or maximum): one record for every joint, written from the controller's loads. The knee research's draft of record 0003 (dg-002, PR 102) is folded in when that research is reviewed. Record 0049 (spine) stands; this record states whether the controller's spine loads agree with it, and amends 0049 only if they do not.

Every node that waited on rm.v1-stage2-closed waits on this record.
