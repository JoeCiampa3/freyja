# Memo 171: the flat brake resistor and the split switch box are in Harmonia

STATE: base 52d2819ac507 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5196/5286 | dirty no

**Review: light.** Reading time about four minutes. One decision is still open, and it is the one you are already weighing: the computer's 24 V supply.

## Decision summary

- **Both changes you agreed to are in.** The flat brake resistor is a third working pick, which you can switch off like the others. The eight small resistors stay beside it as the fallback. The split switch box replaces the old box everywhere.
- **The belly gets easier, but does not fit yet.** With only the power electronics in it, it is 10.8 mm short. It was 13.1.
- **What is left of that is the 24 V converter alone.** The box converter misses by the same 10.8 mm in an empty belly, so nothing else we shrink can help while it is there.
- **With the small converter board, the belly fits with 18.3 mm to spare.** With two battery packs beside it, it is 2.9 mm short. The board is in Harmonia as an option, not as a choice.
- **The switch box pieces find room in the gaps.** The pelvis pieces fit in all 12 pelvis layouts, and the chest pieces in 11 of 12. In the belly the battery switches fit in all 16 layouts that have packs.
- **The pieces do end up close together,** as you hoped: 63 to 98 mm apart at most in the pelvis, 98 to 205 mm in the chest.
- **No whole body plan fits yet.** The pelvis and the chest are still too full of motors, and these parts were never the reason there.

| How far the belly is from fitting | Before | Now, box converter | With the small board |
|---|---|---|---|
| Power electronics only | -13.1 mm | **-10.8** | **+18.3** |
| + 2 battery packs | -17.3 | -13.3 | -2.9 |
| + 4 battery packs | -24.9 | -14.5 | -11.6 |
| + front-back spine motor | -21.3 | -18.2 | -15.5 |
| + spine motor and 2 packs | -23.5 | -19.4 | -17.9 |
| + spine motor and 4 packs | -25.6 | -22.9 | -18.5 |

Minus is short, plus is room to spare. Differences under about 3 mm mean nothing: that is how much two searches of nearly the same question differ here.

![The belly before and after](memo171-assets/belly.png)

**For you to decide:** the 24 V supply. I recommend the small board from the room's point of view, since it is the only change left that makes the belly fit. A separate pack for the computer is not in Harmonia, so I can't compare it yet.

**What would change this.** Real board drawings that come out larger than my estimates, or a chest and pelvis whose big parts no longer overlap. Then the gaps are smaller than they look today.

## Where the small pieces went

![The small pieces in the pelvis](memo171-assets/pelvis.png)

![The small pieces in the chest](memo171-assets/chest.png)

| Piece | How many | Where | Size each, mm |
|---|---|---|---|
| Battery switch with its fuse | 3 | against a battery pack, chest or belly | 45 x 25 x 12 |
| Emergency stop board | 1 | chest | 40 x 25 x 10 |
| Limb fuse | 6 | 3 chest, 3 pelvis | 28 x 14 x 9 |
| Capacitor | 4 | 2 chest, 2 pelvis | 28 x 17 x 17 |
| Pull-out plug | 1 | pelvis, just under the skin | 49 x 21 x 10 |
| Brake plate | 3 | belly | 50 x 36 x 6 |
| Brake switch board | 1 | belly, or pelvis with the fallback | 45 x 35 x 12 |
| Small resistor (fallback) | 8 | pelvis | 30 x 18 x 8 |

- **Harmonia now has "gap parts", which is your idea of filling the spaces motors can't help leaving.** The big parts are placed first and stand still. Each small part then takes the free place nearest to the ones already in. So a small part never makes a layout of motors worse.
- **The layouts these gaps come from still overlap,** so the gaps look larger than they will be. I therefore asked each one again with every big part 8 mm fatter all round:

| Pieces | Layouts where all fit | With the big parts 8 mm fatter |
|---|---|---|
| Pelvis, switch box pieces | 12 of 12 | 12 of 12 |
| Pelvis, fallback resistors and their switch | 6 of 6 | 3 of 6 |
| Chest, switch box pieces | 11 of 12 | 6 of 12 |
| Belly, battery switches | 16 of 16 | 13 of 16 |

- **Only the battery switches run out of room in the chest.** The stop board, fuses and capacitors fit every time, even in the harder test. With six packs in the chest there is little free space right beside each pack. A switch could also go inside the pack's own housing, which is not tried.
- **The fallback resistors do suit the gaps.** All eight find room in all six layouts. In the harder test three layouts still take them all, two lose two of them, and one loses seven.

## What it costs in volume

| Segment | Fullness before | Now |
|---|---|---|
| Belly, power electronics only, box converter | 73 % | 58 % |
| Belly, the same with the small board | not an option before | 38 % |
| Pelvis, emptiest plan | 101.7 % | 103.5 % |
| Chest, emptiest plan | 68.4 % | 69.3 % |

The pelvis and chest take the pieces that left the belly. These percentages count 3 to 5 mm of air round every piece, which weighs heavily on small ones. There are 1152 body plans now, was 288, because the brake and the converter each have two options.

## My assumptions, and what is not checked

- **Estimated sizes:** all the boards (battery switch, stop board, limb fuse, brake switch, converter board) and the room round the small resistors. None of them is designed. All masses of the switch pieces are my guesses too.
- **Which limb fuse goes where:** I put the arms' and neck's in the chest and the legs' and spine's in the pelvis.
- **Wiring:** 0.09 l and 0.25 kg between the pieces, all counted in the belly. No wire is routed.
- **The brake plates need flat metal.** Harmonia only checks that a plate is within reach of a rim it could be mounted to, not that a flat surface of 50 x 36 mm is there. In the picture they lie at odd angles. This is your own condition for keeping the flat version, and it stays open until there is a frame.
- **Cooling:** the converter board and the plates both want metal to shed heat into. Not checked.
- **The belly's "what would help" table on the placement page is gone,** because it belonged to the old parts. I did not run it again for the new ones.
- **The old switch box and brake box are gone from the live plans,** not kept as options. Git has them.

## Limits I chose

| Number | Value | Why |
|---|---|---|
| Air between two small pieces | 3 mm | they are potted boards; big parts keep their own 5 mm |
| Battery switch to its pack | within 10 mm | short thick cable; one switch to a pack |
| Plug under the skin | within 10 mm | you must reach it through a hatch |
| Fatter big parts in the harder test | 8 mm | memo 170's number |

None was changed after seeing a result.

## Mistakes and findings

- **My first harder test was wrong for the battery switches.** It made each pack 8 mm fatter but still asked the switch to sit within 10 mm of the real pack, which cannot be done. It failed every switch. I fixed it, added a test, and ran the 12 chest layouts again.
- **Four new belly runs miss an older check:** the search and the exact check should agree within 1 mm, and these differ by 1.0 to 1.7 mm. All are far from fitting (17 mm or more short), like the 18 runs already on that list. I added them to the list by name and left the limit alone.
- **The brake resistor hardly matters for the belly's result.** With or without the plates it reads the same to 0.5 mm. That agrees with memo 168.

## Base of this work

It builds on memo 158b's pull request (183), because both change Harmonia's pick files. That one should be merged first.
