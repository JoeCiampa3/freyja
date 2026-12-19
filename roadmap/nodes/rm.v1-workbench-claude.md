---
schema: roadmap-node/2
id: rm.v1-workbench-claude
title: "Claude Code tab: a terminal in the workbench running a read-only Claude Code session in the repo, for questions and short read-only tasks"
short: Claude tab
parent: rm.v1-workbench
blocked_by: [rm.v1-workbench-window]
estimate_days: 1.5
done_when:
  type: manual
signed_off: true
---
Joe's ask (musings, 2026-12-05; read-only confirmed 2026-12-15). The session is launched read-only (plan mode, or read-only tools only), and a test shows that it cannot write. Repo edits stay in VS Code or the Claude desktop app. Related: rm.v1-fusion-claude-addin, the same idea inside Fusion. Manual: Joe signs off after asking it a question about the repo from the tab.
