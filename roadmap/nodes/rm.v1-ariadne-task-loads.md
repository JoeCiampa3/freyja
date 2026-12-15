---
schema: roadmap-node/2
id: rm.v1-ariadne-task-loads
title: "Load envelopes cover every v1 sizing task beyond level walking: turning, sit-to-stand, stair ascent and descent and arm swing"
short: Task loads
parent: rm.v1-ariadne
blocked_by: [rm.v1-walk-load-basis, rm.v1-proto-turn]
stub: true
tags: ["region:whole-body"]
---
In v1 although the acceptance test does not need most of these tasks: under the hardware rule, v2 tasks are control work, so the v1 hardware is sized for them now. Turning is the exception, in the acceptance course itself (the course turns at the far end of the rail). The hip yaw and trunk loads of a turn are not in the level-walking envelope.
Falls are not here: they rest on independent sources and have their own subtree, rm.v1-ariadne-fall-loads.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): waits on the controller's walking load basis and its turning milestone; the task loads are expected from the controller too, expanded when this stub nears the frontier.
