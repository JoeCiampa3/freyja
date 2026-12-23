---
schema: roadmap-node/2
id: rm.v1-workbench-fea
title: "FEA pane: each recorded study's mesh, load case and results in the workbench, with its margin against the requirement it checks"
short: FEA pane
parent: rm.v1-workbench
blocked_by: [rm.v1-fea-studies]
stub: true
---
The route is decided (record 0006, accepted): results are `data/fea/<part id>/<study slug>/result.json` (`fea-result/1`) with tracked PNG renders beside them, and each study is a work item. Nothing writes those files yet, so the pane waits on rm.v1-fea-studies and is expanded once a real result exists. Until then the workbench cannot be done, which Joe accepted (2026-12-15): nothing waits on the workbench.
