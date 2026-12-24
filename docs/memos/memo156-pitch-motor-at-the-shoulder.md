STATE: base 460bacf | light study asked by Joe (his answers on memo 152) | tests: see the commit | dirty no

# Memo 156: can the pitch motor sit at the shoulder if the ribs move in?

![Two small pitch motors behind the shoulder, the roll motor inside the ribs](memo156-assets/shoulder-pitch.png)

## Decision summary

- **Yes, but only by carving into the chest.** At today's arm speed and payload, the best layout is two small 69 mm motors sharing pitch, behind the shoulder and beside the
  path the joint takes in a side fall. The ribs must come in 35 mm at the deepest point.
- **The fall travel problem is solved that way.** The joint keeps the full 60 mm we reserve, against 45 today. A motor directly between the joint and the ribs still can't do it:
  it needs a 37 mm dent for 45 mm of travel, or 44 mm for 60.
- **It frees about half a litre of chest in total.** The dents cost 0.20 to 0.24 l per side; the pitch motors in the chest today take 0.47 l per side.
- **The first small motor is nearly free, the second is not.** One needs a 6 mm dent and 0.03 l. The second brings it to 35 mm. One alone can't move today's arm, but memo 152
  found it can if the empty arm slows from 332 to 180 degrees per second. That makes the arm speed study (memo 157) the real decider.
- **Roll stays inside the ribs.** One 87 mm motor fits there with 9 mm to spare and a clear straight line to the joint. Putting it outside as well needs a 47 to 49 mm dent.
- **Your fall load paths mostly hold, with two gaps:** the strut alone can't take a side fall, and a hanging arm hits the ribs early.
- **Memo 152 had the spine 43 mm too far forward.** Corrected here. Its layout with both motors inside the ribs puts the roll motor 11.5 mm into the spine, so that layout is out as drawn.

**Decisions for you**

1. Hold the rib shape until memo 157 says what arm speed we would accept? *Recommended: yes. One motor per side and a 6 mm dent is a far better deal than two and 35 mm.*
2. Keep roll inside the ribs for now, with one short cable through one opening? *Recommended: yes, until the inside of the joint is drawn.*

**What would change this:** a slower arm (one motor is enough), a drive that wastes more than about 30 % (two small motors then fail), or a drawing showing the cables can't turn inside the joint.

## The options

All but the second row keep today's arm: 1 kg at 180 degrees per second, empty at 332. "Dent" is the deepest point the ribs must move in. "Chest lost" is per side.

| Layout | Fall travel | Dent | Chest lost | Verdict |
|---|---|---|---|---|
| Nothing added, travel restored to the 60 mm we reserve | 60 mm | 9 mm | 0.01 l | worth doing anyway |
| One 69 mm motor behind the shoulder | 60 mm | 6 mm | 0.03 l | needs a slower arm |
| **Two 69 mm motors behind the shoulder** | 60 mm | **35 mm** | 0.20 to 0.24 l | **best at today's speed** |
| One 87 mm motor beside the fall path | 60 mm | 47 mm | 0.32 l | worse than two small ones |
| 87 mm motor at the joint, moving with it in a fall | 45 mm | 37 mm | 0.35 l | closest to your picture, costs more |
| Same | 60 mm | 44 mm | 0.60 l | too deep |
| Pitch and roll both outside the ribs | 60 mm | 47 to 49 mm | 0.51 to 0.62 l | too deep |

The two motors weigh 520 g per side together, against 940 g for today's one.

## Findings

1. **Two small motors carry pitch.** They run at 86 to 92 % of their limit when the drive path keeps 90 to 80 % of the power, and just miss (101 %) at 70 %. Nobody has measured a path yet.
   They are rated at 24 V only, so they need a 24 V supply.
2. **"At the shoulder" means 113 to 120 mm behind and inward of the joint,** under the shoulder blade. Most of the lower motor sits where the chest is now.
3. **Pose doesn't change the cable lengths here.** Your worry is right for cables that cross a moving joint. These motors and the joint are both fixed to the chest in normal use, so the pitch
   cables stay the same length in every arm pose. The roll cable changes by about 1 mm, because it twists as pitch turns.
4. **A fall does change them.** The side fall slackens the pitch cables by 25 to 41 mm. A fall onto the arm can stretch them by up to 36 mm, so each needs a link that lets go.
5. **The roll cable still has one undrawn piece.** It must turn onto the pitch axis inside the 58 mm joint ball, because the arm sweeps the space outside. The usual way round this is a cable
   differential, where two motors share pitch and roll. It needs two 87 mm motors per side, which run at 90 to 97 % of their limit at 90 % efficiency and can fail at 80 %.

## Do the fall load paths hold?

| Your intent | Holds? | Why |
|---|---|---|
| Side falls go through the collarbone | partly | The path is clear for 60 mm. But the collarbone meets the sternum 74 mm in front of the spine, so a side fall also twists the chest, by about 2.2 kN·m. |
| Front and back falls go through a sternum-to-spine strut | yes, for load that reaches the sternum | A 30 mm carbon tube sees about 230 MPa end-on at 40 kN. The breasts sit to either side, so something stiff must carry their load to the strut. |
| So the side ribs can move in | yes, if the two rows above are fixed | The same thin tube, asked to resist the side fall's twist alone, would see about 1900 MPa. A 50 mm aluminium-size tube with a 4 mm wall sees about 360. Ribs or a brace at the top of the chest should share it. |

**The arm gets there first.** If the arm hangs straight down, its hard core meets the ribs after 19 mm of travel, about 59 mm below the joint. Held out 20 degrees it is 43 mm, and 30 degrees
gives 58 mm. This is true of today's design too. The arm may swing outward as the joint moves in; that has not been simulated.

## Where the numbers come from

| Number | Source |
|---|---|
| Motor sizes and ratings | `catalog/actuators/`: AKE60-8 (69 x 25 mm, 260 g), AKE80-8 (87 x 32 mm, 570 g) |
| Arm torques and speeds | `data/shoulder/demand.json`, through the same load check as memos 86 and 152 |
| 60 mm travel, 20 kN | adr-0025 D7: 540 J falling sideways |
| Ribs, skin, spine | `data/skeleton/cage_wall.json`, the body scan cache, `data/envelope/reserved/thorax.yaml` |
| Dents and chest lost | [`places.py`](../../experiments/memo156-shoulder-pitch/places.py), results in `data/places/` |
| Motor loads | [`loads.py`](../../experiments/memo156-shoulder-pitch/loads.py), results in `data/loads.json` |
| Fall paths, cable changes | [`fall_paths.py`](../../experiments/memo156-shoulder-pitch/fall_paths.py), results in `data/fall_paths.json` |
| Roll motor's place | [`roll_inside.py`](../../experiments/memo156-shoulder-pitch/roll_inside.py), results in `data/roll_inside.json` |
| The spine correction | [`spine_check.py`](../../experiments/memo156-shoulder-pitch/spine_check.py): memo 152's `geom.py` shifted a list that was already in the right frame |

Background: [memo 152](memo152-shoulder-rework.md) and its [report](../../experiments/dg-016-shoulder-rework/report.md).

## Choices I made

- 3 mm round each motor and at each end for mounts, 2 mm between a motor and the ribs, 3 mm round each cable line. All from memo 152.
- No motor in the breasts, because you chose them as the chest's fall padding (memo 109c). My first search put one there; it looked 15 mm better and was wrong.
- 20 kN times the 1.5 rating for the fall figures (adr-0025 D7).

## How solid

- Dents come from a random search with a local polish, so each is the best found, not a proven best. The two-motor layout landed on 35 to 36 mm in all four restarts.
- No referee has checked this. Not checked: motor heat under the skin, mounts, whether the rest of the chest still fits round the dent, and the ribs' strength with it.
- The strut and collarbone figures are hand arithmetic.
