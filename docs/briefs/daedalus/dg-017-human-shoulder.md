---
id: dg-017-human-shoulder
title: What a shoulder needs to work like a human's, and whether one can be built into her
placement: cloud
daedalus_model: opus
athena_model: sonnet
budget:
  p1_minutes: 90
  p2p3_minutes: 480
  usage_share: 0.10
  rounds: 3
---

# dg-017-human-shoulder

Memo 167. Asked for by Joe on 2026-12-27 20:45Z; he added at 20:47Z that it can take as much time as it needs. Written by Daedalus from Joe's
message and the coordinator's note (this thread was started without a ticket).

## Objective

Joe, verbatim: "determine what is necessary to have a shoulder that is faithful to a humans [...] I am interested in trying to open a new
shoulder architecture, trying to learn from how a human shoulder works. I estimate a low chance of success, but if it works it could solve some
kinematic problems and help with packaging. I know we already tried a ball in socket shoulder, but that should not be off the table for the
research run. before trying to fit anything, daedalus should turn up numbers, those will be useful even if no current solution exists, we log them
somewhere in case they prove useful someday. For example, the speed and torque required to move the clavicle and the attached shoulder joint.
loaded and unloaded, we could always have it be in the neutral position when she lifts something heavy. Then, figure out what is needed to recreate
a human shoulder. Then take the requirements and only then try to build an architecture that will suit the body, try for the current body but keep
going with anything that looks promising but would need a concession (like the increased shoulder volume from the most recent thread)"

Three stages, in this order:

1. **Numbers.** How the human shoulder moves, what holds it, what it carries, and what moving the collarbone and the joint on it takes at
   Freyja's size, empty and with 1 kg, and with the collarbone held in neutral. Each with its source, in one file a later session can find.
   Check Joe's own picture of the anatomy against sources and say plainly where it holds and where it does not.
2. **Requirements.** What a machine must reproduce, ranked by how much of the human's motion each part buys.
3. **Architectures.** Only then, layouts: today's body first, then what a named concession buys.

## Scorer

Daedalus proposes one in P1, applied equally to today's design (record 0025) and memo 166's layout. It must cover: distance of the shoulder
centre from a human's over the poses; reach and distance from poses the drive cannot control; torque, speed and power at every actuator, empty and
with 1 kg; every power path from motor to joint; bearings, housings, cable routing, rib clearance and side fall, counted from the start; the
outside shape; what Joe can make and service.

## Promising

One layout that moves nearer to a human than memo 166's (36, 53 and 77 mm reaching, sideways, overhead, 12-person data), covers the required
arm directions, carries the loads on published ratings, and has every power path and every part above placed in today's body or in a body changed by
one named concession.

## Disproven

No layout does. Give the best few, how far each misses in numbers, and the smallest change that would close it. The numbers of stage 1 and the
requirements of stage 2 are a result either way.

## Frozen

`docs/agents/frozen.md`, with record 0025 as the baseline to compare against, not a wall. Arm speed 222 deg/s empty and 180 with 1 kg
(`docs/levers.md`). No motor rating beyond its data sheet. No purchase, no metal, no use of Joe's computers, no outsourced custom parts, no
second-hand bearings. Project memory `vision-first.md`: no bulky shoulders, no wheels outside the skin.

## Negotiable

The outside shape of the shoulder as a named concession (memo 166's scale, millimetres), the ribs' shape near the shoulder, record 0025 D1 (no
girdle freedom in v1), the axes and their centre, the number of motors. Each crossing is costed.

## Inputs

Records 0025, 0037, 0044, 0053; memos 66 to 73, 149, 152, 154, 156, 161, 164, 165, 166; `data/shoulder/`, `data/skeleton/`, `data/envelope/`.

## Out of scope

Whole-body placement searches, elbow and hand design, detailed CAD, edits to records, Harmonia's files, the sheet or the model, and Joe's
open decision on memo 166.
