---
schema: roadmap-node/2
id: rm.v1-elbow-actuator-selected
title: "Elbow actuator selected and decision recorded"
short: Elbow selected
parent: rm.v1-elbow-actuation
blocked_by: [rm.v1-elbow-load-basis, rm.v1-actuator-sizing-method, rm.v1-elbow-actuator-map, rm.v1-upper-arm-requirements, rm.v1-upper-arm-actuator-peak-req]
estimate_days: 2.0
tags: ["region:arm", "phase:spec", "stage3"]
done_when:
  type: decision
  record: decisions/0018-elbow-actuator.md
---
Stage 3's first part.

Waits on the upper arm's requirement records (Joe, 2026-12-14): the elbow drive is housed in the upper arm, so its room, flexion clearance and mass records bound the choice and its location.
