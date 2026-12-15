---
schema: roadmap-node/2
id: rm.v1-workbench
title: "Unified desktop workbench over the repo: the roadmap, the thread graph, CAD parts, Code's sim runs in a MuJoCo-style viewer, FEA results, the repo's pickers and a read-only Claude Code tab in one app that holds no data of its own"
short: Workbench
parent: rm.v1-ariadne
blocked_by: [rm.v1-thread-viewer]
---
An enabler, like the Workshop: the acceptance test and the final interfaces do not need it, but it makes the work around Ariadne cheaper, and it marks the step Ariadne is. The rule for enablers: nothing on the v1 path may block on one. Joe's budget (revised 2026-12-15, replacing "about one evening"): about a day of sessions with Joe; the leaf estimates are Code's, not a schedule.

Expanded 2026-12-15 (Joe, in chat). The goal is the whole project, as far as it can be, centralised in the workbench; Fusion is the one thing that stays outside. Code has a free hand to add features toward that goal inside these leaves. The shell (Tauri or Electron) and the brief are settled in chat before the first leaf starts and are not nodes: they are not progress in themselves (Joe, 2026-12-15); the shell choice needs no decision record.

Constraints:
- It holds no data of its own: it reads the repo's files and acts only through `fy` commands, so the repo stays the only home of every quantity.
- It absorbs the roadmap viewer and the rm.v1-thread-viewer app as panes rather than reimplementing them.
- Fusion cannot be embedded: the CAD pane shows each part's sidecar and canonical STL and runs `fy cad push`, `pull` and `status`.
- The FEA pane waits on rm.v1-fea-route.
- The landmark picker and the envelope's inspect bundles become panes.
- The Claude Code tab is read-only. Edits to the repo go through VS Code or the Claude desktop app, which have the stronger review path.
