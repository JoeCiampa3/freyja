# dg-017-human-shoulder: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-017-human-shoulder.md`. Numbers behind every line: `package/data/`.

## Scorer

Same solids, skin rule, ribs, arm directions and human paths as memo 166, applied to today's joint, memo 166's kind of layout and every new one: distance of the arm's top end from a human's (two sources),
skin pushed out, rib dent, arm directions lost, least angle between arm and pitch axis (26 degrees today, never less), torque, speed and power per motor, and every rope, bearing, motor and the side fall placed or named as missing.

## Approaches

- **A. One hinge behind the ribs, where the shoulder blade sits, carrying pitch and roll.** Expected: motion error down by two thirds and the pitch wheel in the blade's own pocket. Kill: skin out more than memo 166's, or the
  hinge's motor out of the catalog's reach. Then its motors, three ways: flat on the carrier, long and thin on the carrier like muscles, inside the ribs with ropes through the hinge.
- **B. The ball and socket of dg-016 with a moving socket.** Expected: the fixed socket's worst poses recover. Kill: under 95 % of poses at 2000 N of rope.

## Pruned in P1

- **A collarbone with two hinges at the breastbone.** Follows the centre best (1 to 7 mm in one man, 23 to 36 for the 12-person path) but needs two drives, up to 31 N m, and turns the arm's base by 25 degrees only: the cone the arm
  must swing through stays 94 degrees wide against 96 today (`cone.py`).
- **A collarbone with one tilted hinge.** 23, 31 and 36 mm off with the best angle in every pose, against 9, 16 and 6 for approach A, and a larger moment (31 against 24 N m).
- **Collarbone plus blade, as in a human (five or more freedoms).** Three drives for the girdle alone; approach A already gets within 9 to 27 mm with one.
- **A rolling socket.** The human ball slides 2.5 to 6 mm on its socket. That is a tenth of the 65 to 100 mm the shoulder's centre travels, so it buys nothing worth a mechanism.

## Joe

No card was sent: Joe's standing rule of 2026-12-09 is that Daedalus settles its own gates and Joe reviews the finished research. Daedalus's own answer: A `approve`, first; B `approve`, second.
