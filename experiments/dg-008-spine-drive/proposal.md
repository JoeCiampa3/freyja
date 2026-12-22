# dg-008-spine-drive: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-008-spine-drive.md` (sha256 6af859bde139). Memo 137. Run on branch `claude/project-thread-he1d85`, the
branch this cloud thread is allowed to push; the charter's `exp/daedalus-dg-008-spine-drive` was not created for that reason. No pull
request is opened (overnight rule 5).

## What P1 measured (scripts, not hand estimates)

`package/scripts/loads.py` -> `package/data/loads.json`, on the round 3 column as detailed (no springs, levers and preload of dg-007 C59),
with record 0049's 216 holds and 24 moves mapped to each level by round 2's `moment_at`, and pivot friction from adr-0056 (mu 0.15
expected, 0.22 bound, friction radius 24.99 mm at r_p 12).

| Axis | Governing case | Drive pull F, x1 (frictionless / mu 0.15 / mu 0.22) | F with the 1.5 factor (mu 0.15 / 0.22) | Tendon travel |
|---|---|---|---|---|
| Forward (back pair pulls) | calm forward bend with payload, 142.9 N m at L5/S1 | 3148 / 3675 / 3931 N | 5292 / 5569 N | 43.9 mm forward, 14.9 mm back |
| Back (front pair pulls) | brisk extension, 66.5 N m | 1464 / 1843 / 2013 N | 2626 / 2880 N | same shaft |
| Side | side-bend hold, arm out with payload, 65.7 N m | 2007 / 3263 / 4074 N | 4431 / 5361 N | 13.9 mm each way |
| Twist (carried, recomputed in P2) | dg-007 C33 | 29.3 N m | 44.0 N m | 30.9 deg each way |

F is the differential the drive must make on the axis: back pair less 0.57 x front pair, in N at the back lever. It is the pull that
moves every level off its stop against the case's moment, which is what a return from a full bend needs. Round 3's drive row (172.6 N m
at an 87.7 mm pulley, 1968 N) was the largest over holds in which the stops carry part of the load, so it is lower. Walking at 1.4 m/s
is a held load for the drive (the column is locked in gait): 1893 N forward-back at p95, 918 N side.

Two things already stand out, both carried into P2:

1. Pivot friction is 17 % of the forward pull and 63 % of the side pull (side levers are 21 to 33 mm, the friction radius is 25 mm).
2. With friction, the unfactored return from a full side bend puts 3263 N in one 4 mm side tendon: factor 2.56 on 8.34 kN against the
   4.0 the column was sized to. Forward: 2220 N per back cable, factor 3.76. Round 3 checked the holds, where the stops carry.

## The scorer (proposed here, as the ticket asks)

One script, `package/scripts/score.py`, scores every candidate (an axis module x a link) on the same inputs. Bars are fixed here, before
any candidate is scored.

| Item | Measure | Bar | Why this bar |
|---|---|---|---|
| S1 Lost motion at a load reversal | (a) strand slack over every recurring sample; (b) the travel the motor side must make at a reversal before the tendon moves (friction windup in the link), as tendon travel | (a) none; (b) at most 0.05 deg at the level with the shortest lever: 0.0293 mm forward-back, 0.0186 mm side; twist 0.20 deg | adr-0056 B2 and B4, accepted. With no springs a tendon's lost travel lands on one level, so the drive is charged at the shortest lever |
| S2 Losses | link efficiency in the driving quadrant at the governing load, nominal and bound friction | reported; no bar. A link under 0.5 at the bound is flagged | adr-0035 D6(b): both variants, no tuning |
| S3 Cable life | bending cycles to discard at the candidate's D/d and tension, against walking cycles and bend counts | life at least the counts in `data/duty.json` (walking strides and bends per year, 10 years [design]) | ticket; counts from records 0019 and 0049 where they give them |
| S4 Room | the module and the route on the real outline: pelvis, sacrum, abdomen and chest contents as Harmonia lists them | no overlap with bone kept, skin shell or a Harmonia tenant; clearance reported | ticket; frozen envelope |
| S5 Make or buy singly | every part made on the DMC2 or printer, or bought in ones from a catalogue | no outsourced custom part (frozen) | ticket |
| S6 Service | parts reachable and replaceable without unstringing the column; pre-tension set and checked with the motor absent | yes or no, with the steps counted | Joe's lead: the motor only couples to the shaft |
| S7 Fall | what a fall-size load does: the shaft, the link and the motor each either carry record 0049's corner load x 1.5 or slip at a stated torque | a stated weak point that is not the tendon | ticket |
| S8 Strength | shaft, bearings, drum and cable at the factored load | stress at most yield / 1.5; bearing static factor at least 1.5; cable factor reported against 4.0 | dg-007's rules |
| S9 Maximum motor distance | the longest link that still passes S1(b), S2's flag and S8, per route type, as a function of path length and total bend | more than zero (ticket: Promising) | ticket |

## Approaches

### A1. Lever-matched sector shaft under S1 (bend axes), motor on the shaft or on a cable link
The forward-back shaft lies across the body just under the L5/S1 seat, with a stepped sector whose radii equal the L5/S1 levers
(45.4 mm back, 25.9 mm front), so the four tendons drop straight onto it with no idler; the side shaft lies fore-aft with a 33.4 mm
sector. Each shaft is, in effect, the lumbosacral joint of the model: torque about 240 N m forward (5292 N x 45.4 mm), stroke
+55 / -19 deg. Expected scorer behaviour: best on S4 and S6, worst on S3 (D/d 13 on the front step, 4 mm cable). Kill: no D/d that fits
gives the cable its life, or the sectors do not fit under S1 on the real outline. Cost: 60 min.

### A2. 25 d sector (round 2's radii: 50 mm front, 87.7 mm back)
Same shaft, sectors at the cable maker's bend rule. Torque 464 N m, stroke +28.7 / -9.7 deg. Expected: best on S3, likely fails S4 (a
175 mm sweep in the pelvis) and needs idlers to bring the tendons out to its tangents. Kill: no place on the real outline. Cost: 30 min
(shares A1's scripts).

### A3. Rocker with pinned tendon ends (no cable bent on the shaft)
The tendons end in forks pinned to a rocker on the shaft; nothing wraps. Expected: best on S3, loses on S1 (pin clearance is lost
motion unless the preload loads the pins one way) and on tendon side-shift at the S1 bushes. Kill: side shift over 1 mm at a bush or
pin play over the S1 bar. Cost: 20 min.

### L1. Open cable pair over idlers from a motor drum to an input sector on the axis shaft
Expected: passes S1 to tens of centimetres; cost grows with idler count. Kill: fails S1(b) at 100 mm. Cost: 40 min (one link model).

### L2. Bowden pair (sheathed), preloaded, memo 94b's exact map
Expected: fails S1(b) when it drives the axis shaft directly, passes only with a reduction between the conduit and the shaft, and
loses 30 to 60 % at the bound friction. Kill: no reduction under 20:1 passes S1(b) at 150 mm and 90 deg of bend. Cost: shares L1's.

### L0. Motor on the shaft (distance zero)
The reference every link is scored against. Cost: none.

### T1. Twist: cable or gear sector on the joint from a motor in the chest block
The joint is inside the rigid block, so a chest motor reaches it without crossing a moving level. Recompute the 29.3 N m about the
joint axis from the sim (independent script), then size the sector radius, cable and link exactly as the bend axes. Expected: passes
with a long reach. Kill: no sector radius fits beside the 6905 housing. Cost: 50 min.

### T0. Twist: hollow actuator on the 25 mm shaft (no cable)
The reference for T1. Cost: with T1.

## Pruned in P1

| Approach | The numbers that killed it |
|---|---|
| Bend drive shafts at the top of the column (on T9 or in the chest) | The twist joint is at T8/9, above T9. A chest shaft would put four bend tendons through a joint that turns 30.9 deg each way; T9 itself has 12.75 to 15.5 mm of radius around the flange (dg-007 `twist_choice.json` drive.room). Joe's reason for the single twist joint was that no bend cable crosses it |
| Twist motor in the pelvis, shaft up the middle (Harmonia split `thorax-pair-pelvis-one`'s option A) | It crosses nine bend levels whose bores are 13 to 14 mm and carry the 10 mm wiring sheaf (dg-007 C54): no room for a torque member, and a flexible shaft of that size is `unsourced` for 44 N m |
| Flexible shaft or universal-joint shaft as the link | The axis shafts need 240 to 464 N m; no stock flexible shaft near that was found in `catalog/` or the maker extracts (`unsourced`), and two universal joints add their own play at every reversal. A reduction at the axis would bring the torque down, and then L1 and L2 do the same job with parts already in the repo's catalogue |
| Hydraulic or pneumatic link | Custom cylinders and seals: fails S5 as frozen (no outsourced custom parts) |
| Screw carriage pulling the tendons directly (no shaft) | Not Joe's lead and not an interface a remote motor can couple to; kept only as the fallback the report names if every shaft fails S3 or S4 |
| Full drums instead of sectors | The strokes are 38 to 75 deg; a full drum of the same radius adds no travel and takes 4 to 9 times the area |

## Joe

Joe's standing rule of 2026-12-09 and the ticket ("answer J1 yourself and record the reasoning; no card to Joe mid-run") apply, so no
card was posted. J1 answered by Daedalus on 2026-12-22:

- A1 `approve` (first): it is the direct reading of Joe's lead and the only bend module with a chance on room.
- A2 `approve` (second): the comparison that prices A1's small bend radius.
- A3 `modify: score it on S1 and S3 only, as the fallback if A1 fails cable life`.
- L0, L1, L2 `approve`: one link model, three parameter sets. L2 is expected to fail directly on the shaft; the run states by how much
  and what reduction rescues it, as the ticket's Disproven wording asks.
- T1, T0 `approve`, with the twist load recomputed first.
- Order: loads and twist recompute, room on the real outline, cable-life sources (in parallel, three helpers at most), then modules,
  links, scorer, drawings, record draft.

Reasoning: the ticket's product is an interface, so the run spends its time on what fixes interface numbers (pull, travel, radius,
lost motion per unit of route) and not on choosing motors. The lost-motion bar is taken from accepted record 0056 before scoring so it
cannot be tuned; if it proves unreachable for every link, that is reported with the distance each link reaches at 2 x and 5 x the bar.
