---
schema: roadmap-node/2
id: rm.v1-shoulder-actuators-selected
title: "Shoulder actuators selected and recorded against the shoulder map: pitch, roll and the custom yaw drive"
short: Shoulder sel.
parent: rm.v1-shoulder-actuation
blocked_by: [rm.v1-actuator-sizing-method, rm.v1-shoulder-concept, rm.v1-shoulder-actuator-map, rm.v1-upper-arm-requirements, rm.v1-upper-arm-actuator-peak-req, rm.v1-shoulder-design-review]
estimate_days: 2.0
tags: ["region:arm", "phase:spec"]
done_when:
  type: decision
  record: decisions/0052-shoulder-actuator-selection.md
---
Added after memo 120 (Joe, 2026-12-14): no node carried the shoulder's selection, though adr-0025 says the yaw actuator's selection joins the upper arm's design blockers. One record covers the three axes of adr-0025 D4: pitch and roll through their Bowden chains, and yaw in the proximal upper arm, which is a custom drive (frameless motor with a custom or catalogue reducer) because no catalogue unit fits the arm's ~70 mm inscribed diameter (adr-0025 Amendments). Spec values come from the sizing method and the shoulder drive map, not from this title.

It waits on the upper arm's requirement records because the yaw drive lives in the upper arm: the room, flexion clearance and mass records bound where it can go and what it can weigh. Each candidate is also judged against the upper arm's torque ceiling (rm.v1-upper-arm-actuator-peak-req, adr-0053): a T_pk above it flags the upper arm's structure for redesign. Decision 0052 is the next free number after 0051 (composite recipe).
