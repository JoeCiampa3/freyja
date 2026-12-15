---
schema: roadmap-node/2
id: rm.v1-hip-actuators-selected
title: "Hip actuators selected and recorded against the hip map: torque, speed and backlash for every hip degree of freedom"
short: Hip actuators
parent: rm.v1-hip-actuation
blocked_by: [rm.v1-actuator-sizing-method, rm.v1-hip-architecture-adr, rm.v1-walk-load-basis, rm.v1-hip-actuator-map]
estimate_days: 2.0
tags: ["region:pelvis", "phase:spec"]
done_when:
  type: decision
  record: decisions/0013-hip-actuator-selection.md
---
Replaces rm.v1-hip-yaw-selected (roadmap brief 5), which assumed the cable architecture's separate yaw actuator. Spec values come from the sizing method and the envelope, not from this title. Waits for the regenerated loads (Stage 2 closed) and for the hip architecture, which fixes the axes the actuators drive. Decision 0013 was reserved for the hip yaw actuator and never written, so it is reused.
