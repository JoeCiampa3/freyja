---
schema: roadmap-node/2
id: rm.freyja-v1
title: "Freyja v1 stands, balances and walks 10 m indoors untethered at 0.5 m/s"
short: Freyja v1
parent: rm.freyja
---
Mission: a biomimetic synthetic lifeform, built over decades; v1 is the first
version that stands, balances and walks on its own.

Acceptance: the final leaf of Trials, run against a protocol decision record
written before the attempt. Power and compute are onboard.

Scope rule: work belongs in v1 if the acceptance test needs it or a final
interface needs it.
Hardware rule: every v1 interface is final (mass, power, harness, mounts), so
v2 gains such as speed or spine-assisted gait are control work, not redesign.
Actuators and structure are therefore sized for the full design task set
(walking up to 1.4 m/s, sit-to-stand, stair ascent and descent), although
the acceptance test needs only slow walking.
Modules the acceptance test does not need may be mass- and interface-correct
dummies. The spine is fully actuated in v1; software limits or blocks may hold
parts of it, gait included, to simplify control. If the spine causes trouble,
v1 builds only what gait needs: the spine never blocks v1.
