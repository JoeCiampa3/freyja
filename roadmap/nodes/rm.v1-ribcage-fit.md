---
schema: roadmap-node/2
id: rm.v1-ribcage-fit
title: "A published ribcage and thoracic spine fitted to Freyja's skin, exported to the CAD workbench, with the room it leaves inside and outside the cage measured"
short: Ribcage fit
parent: rm.v1-ariadne-body-plans
estimate_days: 1
tags: ["region:torso", "phase:sim"]
done_when:
  type: artifact
  path: data/skeleton/ribcage_fit.json
---
Joe's idea (2026-12-10): the ribs show under the skin, so the thorax frame follows a real ribcage close to 1:1, and it doubles as the cage around compute. `analysis/ribcage_fit.py` stretches BodyParts3D's bones slice by slice to the body mesh (memo 108) and writes the fit, its checks against the CJC and TJC, and the frame, cage and cavity volumes that replace the thorax frame estimate in `bodyplan/allowances.yaml`. The fitted meshes go to the workbench (`cad/workbench/mesh/ribcage/`, gitignored).
