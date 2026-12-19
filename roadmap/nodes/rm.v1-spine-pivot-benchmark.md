---
schema: roadmap-node/2
id: rm.v1-spine-pivot-benchmark
title: "Ariadne's predictions for the single spine pivot level checked against the built article: CAD mass and the predicted friction, lost motion, stiffness and preload hold against the bench measurements, with the errors recorded"
short: Pivot benchmark
parent: rm.v1-ariadne-part-traces
blocked_by: [rm.v1-spine-pivot-tested]
estimate_days: 0.5
tags: ["region:spine", "phase:bench"]
done_when:
  type: manual
---
Roadmap pass 3 (memo 132, Joe 2026-12-18). Replaces rm.v1-upper-arm-benchmark as the part that first checks Ariadne's predictions against a real one. The upper arm's contents (shoulder yaw and roll, the elbow drive) are Harmonia choices, so it can no longer be designed ahead of the whole body; the spine's size, shape and position are fixed by anatomy, so building it closes no path. The predictions are the ones the spine pivot CAD brief writes into record 0056 before the article is made (its D5 b); the measured values come from rm.v1-spine-pivot-tested. Manual: Joe signs off when the errors are recorded in a memo beside the predictions.

FEA is not part of this check: the test article is mostly printed. FEA's first comparison with a real part comes with the complete spine bench (rm.v1-spine-bench) or the first functional metal part, whichever comes first, when that stub is expanded.
