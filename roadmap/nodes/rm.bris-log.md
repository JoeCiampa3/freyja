---
schema: roadmap-node/2
id: rm.bris-log
title: "Every turn is logged with her internal state, the memories used and the versions running, and any moment can be replayed"
short: Log
parent: rm.bris-measured
blocked_by: [rm.bris-architecture]
stub: true
---
The log is append-only and her state is saved in versions, which is what makes rollback and forks possible later.
