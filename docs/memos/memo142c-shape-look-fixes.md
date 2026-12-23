# Memo 142c: three fixes to the white video look

STATE: base 867bf0be4a6e | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4797/4884 | dirty no

The only failures are the two known cloud ones, `tests/test_workbench.py::test_t2_the_top_bar_has_room_for_the_panes[1100]` and `[1280]`.

## Decision summary

- **What this is.** Three points of feedback on the white look came back from the YouTube project. Two were faults of the figure and are fixed. The third was a badly posed picture, not a fault.
- **Lower back.** Bending forward no longer pushes a wedge of the waist out above the pelvis. The waist now bends smoothly between the pelvis and the chest.
- **Standing foot.** The figure was right and my picture was wrong: I had pointed the standing foot 30 degrees down in the knee-raise pose, so the toes went through the floor. With the ankle straight the foot stands flat.
- **Shoulders.** Each shoulder now has a dark ring between the chest and the arm, like the elbow, wrist, knee and ankle. It shows in every arm position from most angles.
- **It is still drawing only.** 0 physics values differ from the plain model, and the 600-step fall ends in the same state bit for bit.
- **Your decisions.** None. The YouTube project needs the new version of the figure once this is merged.
- **What would change this.** If a physics value ever differs, `tests/test_look_shapes.py` fails.

## Pictures

![Before above, after below: bending, knee raise, arms raised](memo142c-assets/feedback.png)

![Standing](memo142c-assets/views.png)

![Walking, 0.5 m/s, the controller's latest recording](memo142c-assets/walk.webp)

## What changed

1. **The waist is the one soft piece.** Its lower end moves with the pelvis, its upper end with the chest, and the part between them blends. Before, it turned as one rigid piece about a joint near the back, which lifted its lower rear edge out of the pelvis. Checked by eye from the side at 45 and 69 degrees of forward bend, 35 back, 36 sideways, and with the bend split between the two trunk joints.
2. **The shoulder ring** is a flattened dark ball, 52 mm in radius, fixed to the chest 146 mm from the midline. The shoulder bar on the chest was shortened so that it ends at the ring. Both numbers are in `sim/models/mannequin.yaml`. From straight ahead, the lower part of the ring is hidden while the arm hangs down.
3. **Memo 142b said nothing bends but the shoes.** That is no longer true: the waist bends too.

## Choices I made

- The waist blends over 80 mm at the pelvis and 80 mm at the chest, and the ring's size and place were set, by eye from the pictures. They are drawing values.

## My mistakes

- The knee-raise picture in memos 142 and 142b has the standing ankle pointed down, and I did not notice the foot in the floor.
- The wedge was visible in memo 142b's bending picture. I listed it there as a known roughness when it should have been fixed.
