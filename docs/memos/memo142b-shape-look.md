# Memo 142b: a refined shape look for the videos

STATE: base dcdb834b8228 | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4369/4453 | dirty no

## Decision summary

- **What this is.** A second look for the MuJoCo model, made for the videos: still a figure of simple solids like today's model, but with human proportions. It has a smooth head with a hint of a face, a shaped chest, waist and hips, real calves and thighs, hands with fingers, and rounded feet. `compare.png` shows today's model above and the new one below.
- **The clothed human figure of memo 142 is unchanged** and stays the default of `--look`. This one is chosen by name.
- **It is drawing only.** The model file did not change. Every physics value matches the plain model, and a 600-step fall with ground contact ends in the same state bit for bit.
- **How to use it.** `python tools/fy view <scenario> --look shapes` (live). `python tools/fy look film <recording> --figure shapes --out walk.mp4` (video). `fy look still` and `sheet` take `--figure shapes` too.
- **The numbers.**

  | | Now | Reference |
  |---|---|---|
  | Physics values that differ from the plain model | 0 | 0 |
  | Difference after the 600-step fall | 0 | 0 |
  | Gap between sole and floor, standing | under 1 mm | 0 |
  | Drawn triangles | about 326,000 | 430,476 for the human figure |
  | Shoulder with the arm at 170 degrees | clean | the human figure pinches there |

- **Your decisions.**
  1. *Is this the look for the videos?* Recommended: yes, as a first version. Tell me in words what to change.
  2. *Tan or white?* `colour.png` shows a white body with dark joints. Recommended: tan, because it reads as the same model your viewers will see in the older clips. It is two lines in `sim/models/mannequin.yaml`.
- **What would change this.** If any physics value ever differs, `tests/test_look_shapes.py` fails and the look should not be used until it is explained.

## Pictures

![Today's model above, the new look below](memo142b-assets/compare.png)

![Close](memo142b-assets/close.png)

![Four poses](memo142b-assets/poses.png)

![White with dark joints](memo142b-assets/colour.png)

![Walking, 0.5 m/s, the controller's own recording](memo142b-assets/walk.webp)

## Findings

1. **The proportions are your sculpt's.** Each solid is a smooth tube drawn through the outlines of `freyja-body-v3.obj`, cut every few millimetres. The solids meet at the model's own joint centres.
2. **Each solid is rigid and rides one body**, so nothing stretches or pinches at any joint angle. Only the shoes bend, at the toes.
3. **The shoulder keeps the idea you like in today's model**: a bar across the upper chest carries the shoulder, and a rounded cap on the arm turns on it.
4. **The face is the sculpt's, smoothed** until only the brow, nose and chin remain. The ears are left out.

## Where it is still rough

- With the trunk bent 45 degrees the waist shows a step at the back of the hips, because the pelvis is one rigid piece.
- Seen from the front, the chest and the hips are broad, plain surfaces.
- Shoulder width follows the model's shoulder joints, 385 mm apart. The 42 mm fore-aft mismatch with the sculpt (memo 142) is still there and is hidden by the girdle.

## Choices I made

- Ball radii, the shoulder cap (51 mm) and the girdle (43 mm) were set by eye from the pictures. They are drawing values, in `sim/models/mannequin.yaml`.
- `site_group`, a display setting, joined the list of drawing fields the physics comparison skips, because the marker on top of the head is now hidden with the other markers.

## My mistakes

- As in memo 142, the shapes came first and the tests second. The tests did fail before the figure could be chosen by name, and pass now.

## Tests

4369 of 4453 passed, 2 failed: the two top-bar width checks already known to fail on the cloud's fonts (memo 135). `tests/test_look_shapes.py` adds 8 tests and all pass.
