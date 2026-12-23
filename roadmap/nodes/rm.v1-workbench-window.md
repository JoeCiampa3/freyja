---
schema: roadmap-node/2
id: rm.v1-workbench-window
title: "Workbench runs as a desktop app on Joe's PC: one command opens a window over the app, starting and stopping `fy ui` itself, with every current tab working unchanged"
short: Desktop window
parent: rm.v1-workbench
estimate_days: 2.0
done_when:
  type: manual
signed_off: true
---
The shell (Tauri or Electron; Node and Rust are both installed on the PC) is chosen in chat before this starts. The window owns the server's life: it starts `fy ui` on a free port, passes the launch token, and stops it on close. Manual: Joe signs off after opening it on the PC.
