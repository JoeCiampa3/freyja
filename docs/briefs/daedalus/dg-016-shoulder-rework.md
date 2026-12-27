---
id: dg-016-shoulder-rework
title: Rework how the shoulder is driven, so the motors leave the chest and every motor has a buildable path to its joint
placement: cloud
daedalus_model: fable
athena_model: sonnet
budget:
  p1_minutes: 45
  p2p3_minutes: 300
  usage_share: 0.10
  rounds: 3
---

# dg-016-shoulder-rework

Memo 152. Joe approved the study on 2026-12-23 16:45Z ("Yes please"), after his message of 16:42Z. Written by the coordinator. It replaces the cancelled ticket dg-009 (04-dg-009-shoulder-ball.md), whose ball-and-socket question is folded in here as one candidate.

## Objective
Find a shoulder drive concept for pitch, roll and yaw that takes the motors out of the ribcage, or as many as possible, and gives each motor a worked-out route for its power to the joint. Say plainly whether to pursue, park or drop each candidate. Record 0025 (the gimbal shoulder) is the baseline and stays as accepted whatever this finds.

## Joe's candidates, to test first
1. **Pitch at the shoulder,** in the zone now kept free for the fall stroke. He thinks the zone may not need to be that large and could curve round the motor. Work out the crush room a fall really needs with a hard motor there, and what the motor and joint then take.
2. **Roll in an expanded clavicle or fall-stroke member,** as a linear actuator, with cables from the ball nut driving the roll axis. Show how the route behaves as pitch moves.
3. **Roll as a linear actuator in the upper arm.** Tried before and failed; say what blocked it and whether anything has changed. Do not repeat the old sweep.
4. **A rework of the concept,** including his earlier idea of a human-like ball and socket driven by cables. Daedalus adds its own.

## Scorer
Daedalus proposes one in P1, applied equally to the baseline. It must cover: the full path from motor to joint over the whole range of motion (axis angle, cable or link length change, guides, bearings, friction), reach of the required poses and distance from poses the drive cannot control, torque and speed over the recorded arm motions, what a fall does, room in the chest, shoulder zone, clavicle and upper arm with mounts and tool room, outside shape, and whether Joe can make and service it. A concept with any path only assumed is not promising.

## Promising
One layout that covers the required poses, carries the loads on published motor ratings, fits the committed body shape, and has every power path worked out.

## Disproven
No layout does. Give the best few, how far each misses in numbers, and the smallest change that would close it.

## What Joe has already said (project memory `shoulder-elbow-maps.md`, read it in full)
Dislikes cables through or round the ribs, and drives that reach across an axis that moves a lot. Distrusts muscle analogies: muscles drape, motor cans do not. Arm parts must be in series and centred on the arm axis. The forearm keeps its room for wrist and hand motors. He does not want another placement sweep; reason from mechanisms first, then check fit. An answer that ignores one of these must say so and cost it.

## Levers
- Arm specs (speed, payload, range) are frozen: Joe is not ready to tone them down. You may report what one would buy, clearly apart from the result.
- Upper arm diameter may later grow by 10 to 20 mm if he likes the look. Give the main result at today's shape and a second line at +10 and +20 mm.
- Do not count on a wider waist.

## Frozen
`docs/agents/frozen.md`; accepted records except that 0025 is a baseline to compare with; the body's shape; arm length; required motions. No motor rating beyond its data sheet. No outsourced custom parts, no purchase, no metal, no use of Joe's computers. Joe's budget is tight: prefer motors that serve several joints.

## Out of scope
Whole-body placement searches (on hold), elbow and hand design, detailed CAD, edits to records or Harmonia's files. Report the 42 mm shoulder-centre mismatch between body mesh and model (project memory `body-mesh-findings.md`) if it moves the verdict; do not fix it.

## Inputs
Records 0025 and 0053, `data/drives/jnt.shoulder.json`, `data/shoulder/`, `data/skeleton/`, memos 66, 70, 81 to 86, 94, 94b; memo 148 and `bodyplan/` on branch `claude/project-thread-3vdfsb` (PR 174, not merged when written); memo 143 on `claude/project-thread-6q06wh`; memo 149 on `claude/project-thread-kg3aae` (adduction map, proposed only); project memory `shoulder-elbow-maps.md`, `shoulder-ball-socket-idea.md`, `harmonia-mounted-parts.md`, `component-list.md`, `body-mesh-findings.md`. Published robot shoulders, with sources.

## Finish
One page for Joe on the review shelf: a picture of the leading concept in the body showing each motor and its path to its joint, a small table of the candidates (pursue, park, drop, and why), and at most three decisions with recommendations.

## Running it
Follow `docs/agents/daedalus.md` and `/mnt/project-files/holiday-window/00-overnight-rules.md`. Joe's standing rule of 2026-12-09 applies: answer J1 yourself and record the reasoning; no card to Joe mid-run. Copy this ticket verbatim to `docs/briefs/daedalus/` on your branch and commit it first. Use scripts, not hand estimates; look at a picture early; vendor code from another goal's directory before Athena's first round; mark anything read only through a fetch summary as `fetch-summary`.
