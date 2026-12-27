STATE: base 644349e0 (memo 166b) | research run dg-017 asked for by Joe, no pull request | tests: none run, experiment files only | dirty no

# Memo 167: a shoulder that works like a human's

![Where the arm goes: a human, Freyja today, and with one hinge behind the ribs](memo167-assets/poses.jpg)

## Decision summary

- **There is a promising way, but it is not a finished design.** One extra hinge behind the ribs, where a shoulder blade sits, carries the whole shoulder and turns as the arm rises.
- **It moves much more like a human.** Overhead, her shoulder ends up 15 mm from where a human's would be, against 101 today and 77 for the layout from memo 166. Reaching is 12 mm (46 today) and out to the side 25 (74 today).
- **It hides better.** The skin moves out 2 mm, against 6 for memo 166b's layout. With the arm hanging you can't tell it from your sculpt.
- **It needs a third motor per shoulder.** The hinge takes up to 25 N·m and about 215 degrees per second. The motors only fit inside the ribs. They take 0.77 l a side, against 1.59 l planned today, but I only tested an empty chest.
- **Side falls get worse.** Giving the joint 45 mm to move in a fall dents the ribs by 59 mm, against 31 for memo 166b's layout.
- **The ball and socket still fails.** Letting the socket move doesn't rescue it: the best version holds 85 % of arm poses, against 83 % with a fixed socket.
- **Your numbers are logged.** Moving a collarbone and the shoulder on it takes up to 31 N·m, 64 degrees per second and 17 W. Holding it in neutral with 1 kg takes 20 N·m, and no power if a brake holds it.
- **Her shoulder joint may be in the wrong place.** It sits 7 mm outside the tip of her own shoulder. In a human it sits inside, perhaps 2 to 3 cm further in.

**Decisions for Joe**

1. Check where her shoulder joint should sit before detailing any shoulder? *Recommended: yes, first. It would change every layout.*
2. Study the hinge's side fall and its motors next, and keep memo 166b's layout as the fallback? *Recommended: yes.*
3. Allow shoulder motors inside the ribs, if they take half of today's room? *Recommended: yes, for that study only.*

**What would change this:** a joint that moves 25 mm in (the hinge still moves better, but its skin gets worse than a fixed joint's), a chest with no room for three motors, or no way to stop a side fall.

## How it works

![The parts, drawn to scale](memo167-assets/mechanism.png)

A human's shoulder travels 65 to 100 mm when the arm goes overhead. Hers doesn't move at all, so the arm ends up low and wide. The hinge copies that travel with one turning part.
Its angle depends only on where the arm points. The turn also does a second job: it keeps the arm away from the pitch axis, so that axis can point where its wheel is easy to hide.

![Her sculpt, then the skin over each layout](memo167-assets/over-the-drive.jpg)

## Your picture of the human shoulder

| You said | Holds? | |
|---|---|---|
| Ball in a very shallow socket | Yes | 2 to 5 mm deep, on a ball of 24 mm radius |
| The main muscles are on the back, over the shoulder blade, and pull the socket around | Half | Those muscles turn the ball and squeeze it into the socket. Others, from the spine and ribs, move the blade. |
| The socket rolls on the ball, so the centre moves | True, but small | 2.5 to 6 mm. The other 65 to 100 mm is the blade and collarbone. |
| It sits on a hinge on the collarbone | Yes | The collarbone is the arm's only bony link to the body. |
| The deltoid and others move it around | Half | The deltoid mostly lifts the arm. |
| Hold it in neutral for heavy things | Good for her | People don't: a load changes their blade by 2 to 4 degrees. |

So the part worth copying is the blade's travel. The rolling socket isn't worth a mechanism.

## The numbers

| Moving a collarbone and the joint on it, 1 kg of parts riding | Torque | Speed | Power |
|---|---|---|---|
| Empty hand, arm at 222 deg/s | 26 N·m | 64 deg/s | 15 W |
| 1 kg, arm at 180 deg/s | 31 N·m | 52 deg/s | 17 W |
| 1 kg at half speed | 19 N·m | 26 deg/s | 8 W |
| Held in neutral, 1 kg | 20 N·m | 0 | 0 with a brake |

All of them, with sources, are in `experiments/dg-017-human-shoulder/package/data/human_shoulder.yaml`. Many came from page summaries because the journals are blocked here. Those are marked and need a check before a design leans on them.

## The layouts compared

| | Today | Memo 166b | Hinge behind the ribs |
|---|---|---|---|
| Off a human, reaching / side / overhead, 12 people | 46 / 74 / 101 mm | 36 / 54 / 77 | **12 / 25 / 15** |
| The same, one recorded man | 25 / 44 / 59 mm | about 23 / 26 / 33 | 24 / 21 / 43 |
| Skin out at worst, arm hanging to overhead | not fitted | 6 mm | **2 mm** |
| Skin out on the sculpt bent to the pose, hanging / reaching / overhead | - | 19 / 23 / 19 mm | 7 / 25 / 30 |
| Ribs in, no fall travel | - | **10 mm** | 19 |
| Ribs in, 45 mm of fall travel | - | **31 mm** | 59 |
| Motors per shoulder for these axes | 2 | 2 | 3 |

On the one recorded man, the hinge is no better than memo 166b's layout reaching and is worse overhead. The two sets of human data differ, and I don't know which is closer to her.
The hinge was also fitted to the same data it is scored on.

## What is not done

- A stop for side falls. This is the biggest gap.
- The turning wheels, the ropes' path from the motors, the hinge's bearings and the arm twist motor.
- Everything else that has to live in the chest. No body plan fits the chest yet.
- Riding motors: the one strong enough dents the ribs by 46 mm, or 55 with room for a fall.
- With the hinge locked in neutral she keeps about nine tenths of her reach, but some of it has to be slow.
- Rope losses are estimates.

## How it was checked

A second model reviewed it three times: 17 claims held, 4 were weakened and 1 could not be rerun (the ball and socket). It caught two real mistakes of mine. My first rule for the hinge jumped when the arm pointed straight up, and I said twice
that no motor could ride along when a small, too weak one could. Both are fixed, and the fits and loads were rerun.
In the third review's prompt I shortened the commit's id, a small break of our own rule that the prompt goes over word for word.

Full report: `experiments/dg-017-human-shoulder/report.md`.
