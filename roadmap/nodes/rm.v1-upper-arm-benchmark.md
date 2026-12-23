---
schema: roadmap-node/2
id: rm.v1-upper-arm-benchmark
title: "Ariadne's predictions for the upper arm checked against the built part: CAD mass and centre of mass against the weighed part, FEA deflection and strain against the load test, with the errors recorded"
short: UA benchmark
parent: rm.v1-upper-arm-trace
blocked_by: [rm.v1-upper-arm-load-tested]
stub: true
tags: ["region:arm", "stage3"]
superseded_by: rm.v1-spine-pivot-benchmark
---
The benchmark that quantifies how well the Ariadne loop works. Every other segment's fabrication waits on it, wired as each segment stub is expanded; their design waits only on rm.v1-upper-arm-validated. Retired in roadmap pass 3 (Joe 2026-12-18): the benchmark moves to the single spine pivot level, rm.v1-spine-pivot-benchmark. Further measures, such as time through the loop or iteration count, are Joe's to define when this stub is expanded.
