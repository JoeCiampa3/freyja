---
schema: roadmap-node/2
id: rm.v1-workbench-actions
title: "Workbench acts only through `fy`: a whitelist of commands it may start, each with its arguments checked, output streamed to a log pane, and nothing else in the app able to write to the repo"
short: fy actions
parent: rm.v1-workbench
blocked_by: [rm.v1-workbench-window]
estimate_days: 1.5
done_when:
  type: manual
---
Until now the app writes nothing to the repo (CONVENTIONS section 2, `tools/ui`). This leaf changes that, so the `tools/ui` row is edited in the same commit. The whitelist, the argument checks and the token gate each get a test that tries to get past them. Manual: Joe signs off after running a whitelisted command and seeing a command outside the list refused.
