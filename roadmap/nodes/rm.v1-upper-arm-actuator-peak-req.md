---
schema: roadmap-node/2
id: rm.v1-upper-arm-actuator-peak-req
title: "Upper-arm actuator-peak requirement record authored once the actuators that load the upper arm are chosen"
short: UA peak req
parent: rm.v1-upper-arm-trace
blocked_by: [rm.v1-upper-arm-requirements, rm.v1-elbow-actuator-selected, rm.v1-shoulder-actuators-selected]
estimate_days: 0.5
tags: ["region:arm", "phase:spec", "stage3"]
done_when:
  type: manual
---
Split from rm.v1-upper-arm-requirements by Joe's call, 2026-12-13 (memo 120): every requirement that needs no actuator is written there; this leaf adds the one that does. adr-0045 D1 puts the actuator-peak structural case at the requirements, and adr-0019 D1(a) takes T_pk of every actuator that acts across or is mounted on the segment, all at once with the worst signs: the elbow drive, the shoulder yaw drive in the proximal upper arm (adr-0025 D4(c)) and the shoulder pitch and roll drives across the shoulder. The record reads each T_pk by address from the actuator's record (adr-0019 D5) and types none.

The shoulder's selection is rm.v1-shoulder-actuators-selected (added after memo 120, Joe 2026-12-14; it replaced the shoulder map as this leaf's blocker). The record is a demand like the others (`requirement/1`); the factor is added in the generated structural spec.
