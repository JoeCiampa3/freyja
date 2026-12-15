---
schema: roadmap-node/2
id: rm.v1-cfrp-method
title: "CFRP strength and fatigue method added to adr-0019: allowables from a stock entry, the failure criterion, the fatigue basis, and how a laminate's check enters an FEA result"
short: CFRP method
parent: rm.v1-composites-qualified
estimate_days: 1.5
tags: ["phase:spec"]
done_when:
  type: manual
---
adr-0019 D2 says CFRP needs a method of its own before it is used, and adr-0006 D2(f) holds composite checks until it exists. Recorded as an amendment to adr-0019, so a decision criterion cannot read it; manual, Joe signs off. It comes before the recipe because it decides which properties the coupons must measure.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): the method also covers forged carbon (rm.v1-forged-carbon-qualified): nearly isotropic, with more scatter than a laminate, so its allowables need their own basis.
