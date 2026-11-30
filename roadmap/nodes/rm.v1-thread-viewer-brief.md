---
schema: roadmap-node/2
id: rm.v1-thread-viewer-brief
title: "Thread viewer brief written, with the route table, the file whitelist and every gate authored before the work"
short: Viewer brief
parent: rm.v1-thread-viewer
estimate_days: 0.5
tags: ["phase:spec", "stage3"]
done_when:
  type: artifact
  path: docs/briefs/architecture/thread-viewer-brief1.md
---
The Code brief for the leaves below, written in chat once the upper arm's characterization file and CAD sidecar exist, so the page is specified against a real part's records: the real work items with moved addresses, the sidecar address in the mass claim, the fall cases with evidence. It authors the gates of each leaf (thresholds before the work, README section 8), fixes the route table (`/api/thread/...` for data, `/thread#/record/<id>` for pages), decides import versus shell-out for impact, decides what the file reader serves (directories, suffixes, size cap, text only), and tags each leaf Delegate or Pair.

It reuses the roadmap server's request gate and its headless-browser test harness (fetch stubbed, no socket), and the thread fixture scenarios (`general`, `reallocation`, `sources`) as test data, rather than writing new ones. If the brief grows past one session of Code work, split it at the API and page boundary into brief 1 and brief 2, and add the second path to the leaves it covers.
