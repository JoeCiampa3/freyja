STATE: base memo 167e | asked for by Joe 2026-12-28 with a CAD picture, no pull request | tests: none run, experiment files only | nothing in the sheet or model changed

# Memo 167f: the shoulder joint against the bones in Joe's CAD

![The model's joint and the fitted bones](memo167f-assets/joint-and-bones.png)

## Decision summary

- **Joe is right: in the pose of the picture it is more than 16 mm.** The model's joint is 27 mm outside the ball centre of the fitted bones, and 29 mm below it. It is 16 mm outside the bony tip of the shoulder blade, not 7.
- **My 7 mm was wrong as a bone distance.** It used memo 38's "acromion" at 185.8 mm, which is a hand-picked point on the skin, 14 mm lower on the shoulder's slope. The bone tip is at 176.5.
- **Joe's point about the tilt is right too.** The joint sits 40 mm down the arm from the ball centre and only 7 mm off the line to the elbow. Lower that arm about the real ball and the point ends 4 mm outside it and 40 mm below.
- **The standing model gets no such help.** It keeps its joint at 192.5 mm with the arm hanging. There the move is about 20 mm (to 172), with 161 to 183 as the spread of the estimates. Memo 167b said 17 (to 176).
- **New: the height is wrong as well,** by 20 to 29 mm in this pose. The size of the height error with the arm hanging is not settled.
- Decision for Joe: should the rebuild after the remodel set the joint in all three directions from the bones, sideways, height and front to back? Recommended: yes, with the arm's length checked in the same step.
- What would change this: a female shoulder blade in place of the male one. Memo 108's other way of fitting the ribs puts the ball at 134 mm, so the bones are not a precise ruler.

## Numbers

CAD workbench frame, right side, mm. Forward, up, out from the midline.

| Point | Forward | Up | Out |
|---|---|---|---|
| Model's joint (`sjc`) | 15.5 | 1349.3 | 192.5 |
| Bony tip of the fitted shoulder blade | -5.2 | 1403.4 | 176.5 |
| Ball centre of the fitted arm bone (memo 108, wide fit) | 8.3 | 1378.4 | 165.3 |
| Memo 38's skin point | -14.9 | 1388.7 | 185.8 |

**Joe's picture agrees.** With 10 mm small squares the white dot reads about 20 mm outside the tip and 53 mm below it. The dot is 21 mm nearer the camera than the tip, and perspective pushes nearer points outward, which accounts for the difference from 16. That the dot is `sjc` is an inference from this match.

**The bones cannot sit further out in this pose.** Their tip already touches the skin: it is about 1 mm through it.

**Hanging, sideways.** Memo 167b's four routes with the bone tip in place of the skin point:

| Route | Joint from the midline |
|---|---|
| Women's scans, from the bone tip | 169 |
| Recorded man's proportions, from the bone tip | 161 |
| Women's scans, from an average woman's tip | 183 |
| Recorded man's proportions, from an average woman's tip | 174 |

The mean is 172. The routes are not independent. The first two use a tip fitted to a body with raised arms, and a human's joint moves out 4 to 16 mm when the arm comes down, so they may read low.

**Height.** The bone tip is 25 mm above the ball centre in the fitted bones, and about 33 mm in the recorded man at both arm positions. The model's joint is 54 mm below the tip.

**Arm length.** From the fitted ball centre to the elbow is 295 mm; the sheet's upper arm is 255. Moving the joint without looking at the elbow would stretch the arm.

## Effect on other work

Layouts fitted at 176 mm (memos 166d, 167c, 167d, 167e) are 4 mm from the new sideways estimate. The height was not varied in any of them. A higher joint changes the room at the armpit and at the top of the shoulder, so they need a rerun once the place is fixed.

## Reproduce

`experiments/dg-017-human-shoulder/package/scripts/joint_vs_bones.py`, with the bone meshes of memo 108, which stay out of git.
