---
schema: roadmap-node/2
id: rm.v1-spine-drive-interface
title: "Spine drive interface recorded: how each spine axis takes its drive from an actuator, the interface's size, torque, travel and mounting, and how far and by what route an actuator may sit from the column"
short: Spine drive
parent: rm.v1-spine-actuation
blocked_by: [rm.v1-spine-design-answers]
estimate_days: 1.0
tags: ["region:spine", "phase:spec"]
done_when:
  type: decision
  record: decisions/0057-spine-drive-interface.md
---
Roadmap pass 3 (memo 132, Joe 2026-12-18). Joe's lead: each spine axis ends in a drive shaft with its cables pre-tensioned on it, so a motor only couples to the shaft and can sit anywhere; placing the spine's actuators becomes a cable-transmission problem that Harmonia solves with the rest of the body. The record fixes the interface (shaft size, torque, travel, mount) so Harmonia's spine fit-outs can treat the actuators as free to place and charge the cable run to them. The twist axis needs about 29.3 N m (memo 124). The spine concept (record 0017) waits on it.
