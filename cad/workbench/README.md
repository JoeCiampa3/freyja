# CAD workbench

Freyja's numbers as Fusion user parameters with short names, kept in step with the repo. The rules are in CONVENTIONS section 3 (CAD workbench).

| File | Kind | What |
|---|---|---|
| `workbench.yaml` | authored | the parameter list: scalars from addresses or expressions, points checked against the model's joints |
| `params.json` | generated (`fy cad workbench`, `fy build`, the pre-commit hook) | what the add-in applies |
| `PARAMS.md` | generated | the same list as a table to read |
| `FreyjaWorkbench/` | authored | the Fusion add-in (`FreyjaWorkbench.py` does the Fusion calls, `wbsync.py` decides what to change and is tested offline) |
| `FreyjaClaude/` | authored | the Claude panel, a second add-in (below: Claude inside Fusion) |

## Set up once (Joe's PC)

1. In Fusion: Utilities > Add-Ins > Scripts and Add-Ins > Add-Ins tab > the green **+** > pick `cad\workbench\FreyjaWorkbench` in your clone of the repo. Select it, **Run**, and tick **Run on Startup**.
2. Keep Fusion's default **Y up** (Preferences > General > Design, default modelling orientation). The workbench uses ISB axes, the same axes as every part's CAD frame: x forward, y up, z to Freyja's right, mm, origin on the floor under the lumbosacral joint. Right-side points have z positive; the left side's `_l_` points are the mirror (`hjc_l_z = -hjc_z`).
3. File > New Design, then save it once as **Freyja Workbench** (any project folder). Within about 2 s every parameter appears under Modify > Change Parameters. The Text Commands palette (File > View > Show Text Commands) shows a line like `Freyja Workbench: create 106`.

## Daily use

- Place geometry on the names: a sketch point at (`hjc_x`, `hjc_y`, `hjc_z`), a construction plane offset `tjc_y` from the floor, a length `thigh_len`. Your own parameters can have any name; the add-in only touches parameters whose comment starts with `fy:`.
- Do not edit an `fy:` parameter in Fusion: the next sync sets it back. Make your own parameter from it instead (`my_offset = tjc_z + 20 mm`).
- When the repo changes (`git pull`, or `fy build` after a sheet edit, which regenerates `params.json`), the add-in applies it within about 2 s if the workbench document is open, or when you next switch to it. **Sync Workbench** under Utilities > Add-Ins forces it now.
- The add-in never saves. Save the document yourself when you like the result.
- A parameter the repo drops stays in the document and is logged as an orphan, because a feature may still use it. A name clash with one of your own is logged as a conflict and left alone.

## The mesh's posture and the overlay

The unprefixed joint names (`hjc_x`, `tjc_y`, ...) are **in the mesh's posture**: where the repo's registrations put each joint inside the
MakeHuman sculpt (the trunk is the model posed in the sculpt stance; the legs and arms come from their registrations). The `zp_` names are the
model's zero pose (the upright stack the sims start from).

To overlay the body: Insert > Insert Mesh > `cad\workbench\mesh\freyja-body-v3-workbench.obj`, units **mm**, at the origin, no move. It is
the sculpt converted to workbench axes, so it lands on the joints. `mesh_ref_x/y/z` is where the original MakeHuman OBJ's own origin lands, if
you ever bring in another mesh exported from the same MakeHuman file: snap its origin to that point (the original is in decimetres).

## Joint sketches

**Build Joint Sketches** (Utilities > Add-Ins, next to Sync Workbench) syncs, then builds each sketch listed under `sketches` in `workbench.yaml` that the document does not have yet:

- `fy joints midline` on the XY plane: `ljc`, `tjc`, `cjc` (mesh posture);
- `fy joints hjc`, `kjc`, `ajc`, `sjc`, `ejc`, `wjc`: one plane each, offset from XY by the joint's `_z`, because in the mesh's posture the limbs splay.

Each joint is a sketch point with a horizontal dimension `<point>_x` and a vertical dimension `<point>_y` from the sketch origin, so it follows the
parameters on every sync. A coordinate that is exactly 0 (the spine's x at the zero pose) gets a coincident constraint onto the projected axis
instead of a dimension, because Fusion refuses a zero dimension; the message box names each one. The button never edits or deletes a sketch that
exists: delete `fy joints <name>` (and its plane) and press it again to rebuild. The left side is the mirror of the right and has no sketch.

## A worktree just for CAD

The add-in applies whatever `params.json` is on disk in the clone it was installed from. If Code sessions work in that clone, a branch checkout
there changes what Fusion sees. To keep Fusion on `main` only: `git worktree add ..\freyja-cad main` once, install the add-in from
`..\freyja-cad\cad\workbench\FreyjaWorkbench`, and `git -C ..\freyja-cad pull` when you want the latest values.

## Adding parameters

Add a row to `workbench.yaml` (a scalar with `address` and `address_unit`, or `expr` over earlier names), run `python tools/fy cad workbench`, and commit the three files. A point needs the model joint it stands for; the build refuses when it is more than 0.001 mm off.

## Claude inside Fusion

`FreyjaClaude/` is a second add-in, separate from the workbench one: a panel on the right of Fusion where you message a Claude Code session that runs
in the clone the add-in was installed from (memo 150). **It has not run in Fusion yet**; the tests use a stand-in for Fusion's API.

First try:

1. Get this folder into the clone Fusion uses: `git -C ..\freyja-cad pull` once the change is on `main`.
2. In a terminal, run `claude` once and check that it is signed in. The add-in uses that sign-in and stores none.
3. In Fusion: Utilities > Add-Ins > Scripts and Add-Ins > Add-Ins tab > the green **+** > pick `cad\workbench\FreyjaClaude` in that clone > **Run**.
4. Open any design, select a face, and press **Ask Claude** (Utilities > Add-Ins). The panel opens on the right.
5. Send "What have I selected, and what is this document?". The answer should name the face's body.
6. Send "Look at the view and tell me what you see."
7. For the commands, open the upper arm document (`Upper Arm v0`) with Fusion's MCP server on, and send "Is the upper arm part in step with the
   repo?". Then ask for a pull: a yellow card must appear, and **Refuse** must stop it.

If the panel stays blank, the Text Commands palette (File > View > Show Text Commands) has a line with an address that shows the same chat in a browser.

- It reads the active document and never changes it. It reads the repo's files and never edits them.
- `fy cad status`, `validate`, `drift` and `workbench --check` run without asking. `push`, `pull` and `stamp` show a card and run only when you press
  **Allow once**. `pull` and `stamp` write files in the clone Fusion uses, so commit them from there.
- **Stop** ends the answer. A command you already allowed still finishes, so that a push is never cut off half way.
- Each message uses your Claude plan's limits, like Claude Code in a terminal; an API key in the environment is ignored.
- The chat ends when Fusion closes or you press **New chat**.
