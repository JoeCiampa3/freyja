# Memo 146: the six open audit calls

STATE: base 140e3636636d | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4376/4460 | dirty no

## Decision summary

- **What this is.** The six calls left open by Heimdall's audits 3 to 5, done as you approved on 2026-12-22. No model, sheet, tolerance or geometry value changed.
- **Research code on main.** The rule now matches the practice: a goal's folder reaches main when you merge its pull request, and is read-only after that. A result still needs a Hephaestus brief to enter the model or a decision.
- **Skin mass in Harmonia** is now computed from the current body volumes at every build. The head and shank skins moved by 1 gram each; the other five round to the same mass. No body plan changed rank or band.
- **Your Windows username** is gone from the three files. The git history still has it.
- **Six unused scripts** are deleted. Git keeps them.
- **Memos 131 and 134.** Memo 131's summary now shows in the app, and memo 134 no longer holds folder paths from your PC.
- **The "Current Ariadne brief" line** is unchanged, as agreed, until you pick the next brief.
- **Audits 3, 4 and 5** are added to `docs/audits/`, word for word.
- **Tests.** 4376 passed and 2 failed: the known top-bar width test, which fails only on the cloud's fonts.
- **Decisions for you:** none.
- **What would change this.** If you want a merged research folder to be editable after all, the rule has to change again before anyone edits one.

## What changed

| Call | Change |
|---|---|
| Research code | `CONVENTIONS.md` section 2, the `experiments/<id>/` row; the same rule where it was repeated, in `CLAUDE.md`, `docs/agents/hephaestus.md` and `docs/agents/daedalus.md` |
| Skin mass | `allowances/1` takes `wall_kg_per_l` in place of `mass_kg`: the mass is the ledger's `skin_volume_l` less `inner_volume_l` at the policy shell, times that density. Seven shell-and-skin rows use it at 1.07 kg/l, the density they already had |
| Username | `audit2-open-carryovers.md`, `workbench-brief1.md`, `memo98b-agent-team-part-b.md` |
| Scripts | `analysis/diag_arm_anchors_b.py`, `sim/scripts/frame_offset_diag.py`, `tools/run_viewer.py`, and `check_thigh_inertia.py`, `static_grav_check.py`, `thigh_com_check.py` under `sim/scripts/validation/sprint1/` |

## Findings

1. **The stale copies cost at most 1 gram.** Head and neck 0.879 to 0.878 kg, shank 0.571 to 0.570 kg. The whole-body difference against the sheet moves from -17.308 to -17.311 kg. All 288 body plans keep their rank and band.
2. **The board now goes stale by itself.** The skin volume is part of the board's input hash, so a rebuilt body makes the board test fail until `fy bodyplan build` runs. No placement run had to be repeated, because a placement does not read mass.
3. **One leftover file.** `sim/scripts/validation/sprint1/thigh_check.xml` was read only by a deleted script. It was not on the list you approved, so it is still there.

4. **One test held the old rule.** `test_agents.py` compares a `CLAUDE.md` paragraph with agent team brief 2, word for word. It still does, except for the one sentence you changed.

## Left open

- The trunk's three skin masses (thorax, abdomen, pelvis) are still typed guesses from the tenant list, not copies of a ledger value. They were not part of the finding.
- For the next loose-ends bundle: the typed torque values in `req.upper_arm.actuator_torque_ceiling.yaml`, and the two Winter fractions without a page number.
- On a PC with the fitted meshes: rebuild the spine model files, and stop if a number moves (audit 5 rank 15).
- Audit 5 quotes memo 134's old folder paths as evidence. Audits are kept as written.
