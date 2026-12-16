---
schema: roadmap-node/2
id: rm.v1-workbench-pickers
title: "Landmark picker and the envelope's inspect bundles open as workbench panes, loading their files from the repo instead of a file dialog, with the picker's output written only through a `fy` command"
short: Picker panes
parent: rm.v1-workbench
blocked_by: [rm.v1-workbench-actions]
estimate_days: 1.5
done_when:
  type: manual
---
`tools/landmark-picker/` stays one self-contained page (CONVENTIONS section 2); the pane hosts it and feeds it. Manual: Joe signs off after opening an inspect bundle and saving a pick from the pane.
