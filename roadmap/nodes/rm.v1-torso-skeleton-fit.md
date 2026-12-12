---
schema: roadmap-node/2
id: rm.v1-torso-skeleton-fit
title: "The lumbar spine, discs, sacrum, pelvis and femurs fitted inside Freyja's body mesh below the memo 108 ribcage, placed by the model's hip and lumbosacral joints and checked against her skin, exported to the CAD workbench"
short: Torso skeleton
parent: rm.v1-ariadne-body-plans
estimate_days: 1
tags: ["region:torso", "phase:sim"]
done_when:
  type: artifact
  path: data/skeleton/torso_fit.json
---
Joe's ask (2026-12-12): continue the fitted skeleton through the rest of the torso, the spine through the abdomen and the pelvis, to help him see where parts will go. `analysis/torso_skeleton_fit.py` (memo 112) keeps the memo 108 ribcage and spine as they are, places the BodyParts3D pelvis on the two hip joint centres (record 0047) and the lumbosacral joint, bridges L2 to L5 between the two, and runs each femur from the HJC to the KJC. The skin checks the result. The meshes go to the workbench (`cad/workbench/mesh/skeleton/`, gitignored).
