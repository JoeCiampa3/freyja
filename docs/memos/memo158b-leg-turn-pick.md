# Memo 158b: the geared motor in the thigh bone is now a pick you can switch

STATE: base 47e6ea2341d1 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 5030/5119 | dirty no

**Review: light.** Reading time about three minutes. Nothing to decide.

## Decision summary

- **Harmonia has a second working pick:** the leg is turned by a geared motor in line with the thigh bone, with no wheel round it. You agreed to it on memo 159.
- **Each pick now has its own switch** in the app's Harmonia tab. Before, one switch turned them all on.
- **No body plan was removed.** The hip has a new option beside the old one, so there are 288 plans, was 144. The new pick matches 144 of them, and both picks together match 48.
- **By itself the pick makes the thigh 5.8 mm easier:** 14.7 mm short, was 20.5. It still does not fit, and neither does any whole body plan.
- **Your condition is written next to it:** no real motor has been shown to work there yet. So is your preference for a crossed roller bearing at the joint, and for a planetary gear or direct drive over a strain wave gear.
- **You were right about the eRob90T.** With its 96 x 120.8 mm size the thigh is about 25 mm short, worse than the wheel. Memo 159 used a shorter version, the eRob90I, at 90 x 76 mm. That size comes from a seller's page; the maker's brochure lists the I version at 98.9 mm long.
- **Your idea of the AKE90-8 straight on the joint fits best of the ones I tried:** about 10 to 11 mm short. Its problem is strength. Memo 159 has it at 154 % of its limit under today's rules and 80 % under the eased ones.

![The thigh with three ways to turn the leg](memo158b-assets/thigh.png)

**What would change this.** A real motor and gear of about 90 x 76 mm that gives 24 N·m on a hard stride, 57 N·m on the worst one, and 41 rpm. Or friction and load numbers that let the AKE90-8 do it alone.

## Sizes tried in the thigh

All with today's rules, the side-swing motor above the turning joint and the knee motor below it.

| What turns the leg | Turning on a bearing pair, 55 x 34 mm | Turning on a crossed roller, 95 x 15 mm |
|---|---|---|
| Wheel and ropes (memo 148) | -20.5 mm | not run |
| **Geared motor, 90 x 76 mm (the pick)** | **-14.7** | -18.0 |
| eRob90T, 96 x 120.8 mm | -25.0 | not run |
| AKE90-8 in a casing, 113.5 x 49.5 mm | -10.2 | -11.4 |

- **The first two rows of the pair column are full searches.** The rest are quick ones. A longer search could find a few mm more.
- **A crossed roller this wide costs 1 to 3 mm of room here.** It is short, but nearly three times as wide as the bone, so it meets the side-swing motor's drum. The comparison flatters the pair: memo 153's rules ask for a pair about 65 mm long, not 34. So this is no argument against a crossed roller.
- **The crossed roller's size is THK's RU66** (35 mm bore, 95 mm outside, 15 mm wide). I took it as an example. Its load rating is not checked against the hip.

- **In the pick's run the side-swing motor is also 14.7 mm too far from the bone to be bolted to it.** The search spreads its shortfall over every rule alike, so that is the same 14.7 mm, not a second problem. One pinned count in a test went from 24 such parts to 25 for it.

## How to use it

| You want to | Do this |
|---|---|
| Look at only the plans with one pick, or both | the switches after "Only plans where:" above the board |
| Read why, and what would reopen it | the "Working picks" fold in the same tab, or `bodyplan/PICKS.md` |
| Undo it for everyone | set `status: open` in `bodyplan/picks.yaml`, then `python tools/fy bodyplan picks` |

`bodyplan/PICKS.md` now also says what each pick does by itself. With two picks on, the old table compared only "both" against "not both", which hid it.

## Where the numbers come from

- **The pick's size, 90 x 75.9 mm and 1.51 kg:** [a seller's page for the eRob90I](https://rcdrone.top/products/zeroerr-erob-90-i-motor), version V6 without a brake. The same page lists a V3 at 98.9 mm, the length in the [maker's brochure](https://www.hannovermesse.de/apollo/hannover_messe_2024/obs/Binary/A1338527/Product%20Brochure%20V1.15%20Compressed.pdf).
- **The eRob90T, 96 x 120.8 mm and 2.6 kg:** the maker's site, as you read it. The brochure and a [seller](https://rcdrone.top/products/zeroerr-erob-90-t-motor) say 123.8 mm.
- **The crossed roller:** [THK's RU table](https://tech.thk.com/en/products/pdf/en_a18_022.pdf).
- **Torque, speed and strength:** memo 159, a light study that is not refereed and not in the repo.
- **Room rules:** memo 148's, unchanged. The motor's 0.38 kg bearing pair and the 5 mm gaps are its estimates.
- **The placement:** run `pl.a1a236a074da`. Memo 159 got the same 14.7 mm with its own script.

## What is not checked

Cables past the turning joint, the motor's housing as a piece of the bone, bearing loads, heat and shocks. The two driver boards stay in the count, although an eRob has its driver built in.

## My mistakes

- **My first run stacked the thigh in an order that can't be built,** with the knee motor above the joint that turns the leg. It read 14.2 mm short. The turning motor may now sit only 110 to 200 mm below the hip, which keeps the order right, and a test checks it. Memo 159 had already warned of this.

**Tests.** 5030 of 5119 tests pass. Two fail: the known cloud ones in `tests/test_workbench.py` (the top bar at 1100 and 1280 px, a font difference), not from this work. The rest are skipped or expected to fail. One page test in `tests/test_ui_graph.py` failed once while the machine was busy, and passed before that and twice after it on the same files.
