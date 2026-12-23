# Memo 150: Claude inside Fusion

STATE: base d313c4731d58 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4835/4923 | dirty no

## Decision summary

- **What this is.** A second Fusion add-in, `cad/workbench/FreyjaClaude/`. It opens a panel beside the model where you message a Claude Code session running in the clone. It is the first version of the roadmap node `rm.v1-fusion-claude-addin`.
- **It has not run in real Fusion yet.** It was built in the cloud and tested against a stand-in for Fusion's API. The first try is yours, about 10 minutes, with the steps in `cad/workbench/README.md` under "Claude inside Fusion".
- **What Claude can see.** The open document (components, parameters, features with errors, your selection, a picture of the view) and the repo's files.
- **What Claude can change.** Nothing by itself. It can ask to run `fy cad push`, `pull` or `stamp`; each shows a yellow card and runs only when you press **Allow once**. No answer within 4 minutes is a no.
- **The workbench add-in is untouched.** The two are separate; you can remove one without the other.
- **Sign-in and cost.** It uses the Claude sign-in already on the computer, stores none, and draws on your plan's limits. It ignores an API key, so it cannot bill one.
- **Decisions for you:** none before the first try. The small calls I made are listed below; each is easy to reverse.
- **What would change this.** If the panel stays blank or Claude Code cannot be found from inside Fusion, the first try shows it in steps 4 and 5.

![The panel: Claude asks before a push (left), and after you allow it (right)](memo150-assets/panel.png)

The panel above is the real page, with scripted answers and made-up lengths in place of Claude's.

## What was checked, and what was not

| Part | Checked here | Left for the first try |
|---|---|---|
| Panel page | Chromium: send, card, allow, reload, new chat | Fusion's own browser |
| Claude Code | 2.1.357 connects and gets exactly 7 tools: 3 for files, 4 of ours | A real answer: this cloud machine has no sign-in for it |
| Reading the document | A stand-in that fails any API call off Fusion's main thread | The real API |
| Commands | A stand-in `fy`; the real command list against `fy cad`'s parser | A real pull or push |
| Windows | Nothing | All of it |

The API names come from Autodesk's reference pages and from `bridge.py`, which already runs in Fusion. Reading areas and volumes with `formatInternalValue` in mm^2 and mm^3 is a guess: the page I could read shows only lengths and accelerations.

## Calls I made

1. **Repo files are read-only in the panel**, the same as the Claude tab in the app. Edits stay in VS Code or the desktop app.
2. **No geometry edits.** The node asks for reading and the bridge commands, and `CONVENTIONS.md` rule 12 keeps features yours.
3. **`stamp` is on the list, behind the card.** The press counts as you saying so.
4. **A separate add-in**, so a fault here cannot stop the parameter sync.
5. **One claude run per message**, continued by session id. It costs a short start each time, and Stop can never leave a stuck session.
6. **An API key in the environment is dropped** before Claude starts.

`CONVENTIONS.md` changed in three places: the `cad/` row, the authored-files row, and rule 12, which now says what this add-in may do.

## How it works

The add-in starts a small web server on this computer only (127.0.0.1, random port). The panel and Claude Code each get their own random address, new at every start. Claude's address cannot press the panel's buttons. Every Fusion call is handed to Fusion's main thread, as Autodesk requires, and a read gives up when Fusion is busy with a command.

## Mistakes

- I first branched from an old local `main` and moved the work to the current one before the first commit.
- I tried to find a typed copy of Fusion's API by guessing package names. The session's safety check stopped it, rightly: a guessed name can be anyone's package. Autodesk's own pages replaced it.
- I set a graphics variable (`MUJOCO_GL=egl`) for the first test run that this machine cannot use, which broke two files that load MuJoCo. I stopped that run and started it again without it.

## Tests

The add-in's own 34 tests pass in about 5 s. `fy test` on this branch ran 249 files and reused 9: 4751 passed, 3 failed. One failure was this change's: `test_testkit.py` keeps a list of every environment variable the code reads, and the new one was missing from it. It is on the list now. The other two are the known top-bar width tests in `test_workbench.py`, which fail only on the cloud's fonts (memo 146).
