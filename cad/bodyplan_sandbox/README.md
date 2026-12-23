# Body plan sandbox

A Fusion document for trying body plans by hand: **Freyja Body Plan Sandbox**, in Joe's Fusion project **Freyja**. Harmonia's parts (memo 148) stand on shelves beside the body.
It is Joe's scratch file: nothing in the repo reads it, and it is not a bound document (CONVENTIONS, CAD terms).

| File | Kind | What |
|---|---|---|
| `make_plan.py` | authored | reads the part sizes from Harmonia's files at a git ref, never typed copies, and writes `plan.json` |
| `plan.json` | generated | every part, room, joint centre and shelf position |
| `fusion_sandbox.py` | authored | runs inside Fusion; works only in the document it marked as its own |
| `run_fusion.py` | authored | builds the document, or swaps its skin |

Frame: the CAD workbench's (mm, x forward, y up, z to Freyja's right, sole at y = 0).

## What is a guess

- A name ending in `~est` is an estimate (mostly memo 143, not accepted by Joe); `~est shape` means only the volume was estimated and the box is Harmonia's guess at a shape. No mark: a maker's size.
- The red rooms, the collarbone tubes and the plate under L5-S1 come from Harmonia's segment frames, moved here by the hip or shoulder joint. That skips the envelope's small height stretch, so they can sit a few mm off.
- Mounting plates, drums, tool room and cables are left out. The human shoulder blades and collarbones, the slim upper spine and the limb tubes are there but switched off.

## Swap the skin

Export the body from MakeHuman as `data/makehuman/SOURCE.md` and memo 31 say, open the document in Fusion, then:

    python cad/bodyplan_sandbox/run_fusion.py skin data/makehuman/freyja-body-v4.obj --out <a folder outside the repo>

Only the skin changes. The bones, joint centres and rooms still belong to v3 until the envelope is rebuilt on the new body. It does not save.

## Build a fresh one

    python cad/bodyplan_sandbox/make_plan.py
    python cad/bodyplan_sandbox/run_fusion.py build --out <a folder outside the repo> --bones <a clone's cad/workbench/mesh>

It refuses to run while a sandbox is open, and refuses to save over the existing one. The bone meshes are CC BY-SA 2.1 JP (BodyParts3D; pelvis from NIH 3D), gitignored, and never committed.

Fusion pins the first component of every group to that group, so a part moved there snaps back. The builder frees each part and checks it.
