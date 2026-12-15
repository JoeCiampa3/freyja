---
schema: roadmap-node/2
id: rm.v1-proto-payload
title: "Prototype controller holds each payload pose of record 0049 standing and walks with it at 0.5 m/s without a fall, against thresholds set before the run"
short: Proto payload
parent: rm.v1-controller-prototype
blocked_by: [rm.v1-proto-walk-1p4]
estimate_days: 2.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: sim/benchmarks/proto_payload.json
  pointer: /passed
  op: ==
  value: 1
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). The payload poses are the spine load basis's (record 0049); their loads can later check that record.
