---
schema: roadmap-node/2
id: rm.v1-upper-arm-actuator-peak-req
title: "Upper-arm actuator-peak requirement written as a torque ceiling (4 times each actuator's peak demand) that actuator selection is checked against"
short: UA peak req
parent: rm.v1-upper-arm-trace
blocked_by: [rm.v1-upper-arm-requirements]
estimate_days: 0.5
tags: ["region:arm", "phase:spec", "stage3"]
done_when:
  type: manual
---
Split from rm.v1-upper-arm-requirements by Joe's call, 2026-12-13 (memo 120), and turned round on 2026-12-14 (memo 120b, adr-0053): the requirements feed actuator selection, so this record no longer waits on it. adr-0019 D1(a) takes T_pk of every actuator that acts across or is mounted on the segment: the elbow drive, the shoulder yaw drive in the proximal upper arm (adr-0025 D4(c)) and the shoulder pitch and roll drives. Until each is selected, adr-0053 puts its ceiling, 4 times its peak output demand, in T_pk's place. The record is `req.upper_arm.actuator_torque_ceiling`.

The selection nodes (rm.v1-elbow-actuator-selected, rm.v1-shoulder-actuators-selected) wait on this leaf, because the ceiling is one of the things a candidate is judged against. A selected actuator whose T_pk exceeds its ceiling flags the upper arm's structure for redesign (adr-0053 D5); no software torque cap is credited.
