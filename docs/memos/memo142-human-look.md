# Memo 142: a human-looking model for the videos

STATE: base ba95a06aa5ad | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4345/4428 | dirty no

## Decision summary

- **What this is.** The MuJoCo model can now be drawn as a person: face, eyes, blonde ponytail, hands, a light long-sleeved top, navy leggings and white trainers. She moves with any simulation, gait replay or controller recording. `before-after.png` below shows the change.
- **It is drawing only.** The model file `sim/models/freyja.xml` did not change. The figure is laid over a copy of it in memory. Masses, inertias, joints, contact shapes and solver settings are equal number for number, and a 600-step fall with ground contact ends in exactly the same state, bit for bit, with and without her.
- **No load, sizing number or controller result is affected**, and none may be read from the figure.
- **How to use it.** `python tools/fy view <scenario> --look` (live). `python tools/fy look film <recording> --out walk.mp4` (video). `python tools/fy look still --out her.png` (picture).
- **The numbers.**

  | | Now | Reference |
  |---|---|---|
  | Physics values that differ from the plain model | 0 | 0 |
  | Difference after the 600-step fall | 0 | 0 |
  | Gap between shoe sole and the floor, standing | under 1 mm | 0 |
  | Drawn triangles, live view / film | 430,476 / 1,353,180 | plain model: a few dozen solids |
  | First start (later starts use a cache) | about 12 s | plain model: under 1 s |
  | Time per 720p film frame on the cloud's 4 CPUs | about 2.5 s (10 renders per frame, two films at once) | a PC with a graphics card should be far faster (not measured) |

- **Your decisions.**
  1. *Is this the look you want?* Hair, eye and clothing colours, and the lines of the clothes, are plain numbers in `sim/models/look.yaml`. Recommended: tell me what to change in words and I will do it.
  2. *The shoulder reminder you asked for* (17 December). The sculpted body's shoulder joint is 41.8 mm behind and 9.2 mm below the model's. The figure hides this with a blend at the shoulder. Recommended: a short audit of which one is out of date, as a separate task, before the shoulder design uses either.
  3. *The floating feet reminder.* In the Camargo gait replays the feet float 27 to 53 mm and slide. A better-looking figure makes that easy to see. Recommended: film the controller's recordings, whose feet are on the floor, and leave the replays alone.
- **What would change this.** If any physics value ever differs between the two models, `tests/test_look.py` fails, and the figure should not be used until it is explained.

## Pictures

![Before and after](memo142-assets/before-after.png)

![Eight views](memo142-assets/sheet.png)

![Six poses](memo142-assets/poses.png)

![Walking, 0.5 m/s, the controller's own recording](memo142-assets/walk.webp)

The walk is `walk-0p5_walk-0p5_s0_129g.npz` from the controller branch (PR 147), 12 to 18 s. That run holds the arms still, so she does too.

## Findings

1. **The physics is untouched.** `physics_differences` in the test compares every array, option and constant of the two compiled models except the drawing ones (listed in `DRAWN`: colours, materials, textures, skins, lights, cameras, display groups and names). None differs. A second test changes one value on purpose and checks that the comparison catches it. `hold_pose` run through `fy view`'s own loop also gives the same joint angles with and without `--look`.
2. **The body is your sculpt, not a stock figure.** The surface is `freyja-body-v3.obj`, weighted to the model's bodies by the same MakeHuman weights as the sim pane's skin (memo 127), then smoothed to a finer mesh. The hands curl a little, the shoulders are rounded, and the upper eyelids are lowered 5 degrees from the sculpt's wide stare. These changes exist only in the drawing; the sculpt file did not change.
3. **Hair, clothes and shoes are built from code**, because MakeHuman's own asset repository is not reachable from this session. No outside asset was added, only files already in the repo: your sculpt, MakeHuman's base mesh, and the skin texture that came with your v2 export. MakeHuman's `LICENSE.md` puts all its bundled assets under CC0 and allows them in exports, so the videos need no credit line. The texture's file name is that of a bundled skin; I could not compare the two files byte for byte from here.
4. **The body under the clothes is cut away.** Only the head, neck and hands are bare skin, and a test checks it.

## Where it still looks wrong

- **Arms raised nearly overhead** (checked at 170 degrees; 90 looks right) pinch at the shoulder. The model has no collarbone or shoulder blade joint, so the whole lift happens at one point. A real fix is a change to the model, so I left it.
- **The face does not move.** No blink, no mouth, no eye movement. A slow blink and small eye movements would do most for videos.
- **The ponytail and clothes are stiff.** They follow the head and body and do not swing or fold.
- **The app's sim pane and the controller's own recorder still draw the old figures.** Any recording can be filmed again with `fy look film`.

## Choices I made

- Body surface against the committed v3 mesh when the helper surfaces are rebuilt: limit 0.02 mm, set by the file's rounding before the check; measured 0.0105 mm.
- Shoe soles within 1 mm of the floor when standing: below what a viewer can see.
- Films average 12 renders per frame with the lights and camera shifted slightly, which gives soft shadows and smooth edges. 1 is a quick draft and 32 is smooth.
- The studio's shadow area is doubled (`shadowclip` 2), because at 1 the floor showed speckles about 2 m from her. The film's floor has no edge; the model's own is 10 m to each side, and the controller's walk goes 10.6 m.
- Films use the coarser mesh unless `--detail 2` is given: the finer one took over 7 s a frame here, and at full-body distance I could not see a difference.

## My mistakes

- The tests were written after the code, not before it, against rule 1. I worked from pictures first. The comparison test was then checked by breaking it on purpose.
- The first versions of the top and leggings poked through each other with the hip bent 90 degrees. The hem is now higher and the pose sheet shows it clean.
- The full test run caught one fault of mine: the film command read an environment variable the test tool does not track. It no longer reads it.

## Tests

4345 of 4428 passed, 2 failed. The 2 are the known top-bar width checks, which fail on the cloud's fonts and were already failing on main (memo 135). The figure's own file, `tests/test_look.py`, has 21 tests and all pass.
