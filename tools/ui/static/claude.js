/*
 * The Claude tab (workbench brief 1, decision 3 and T5): a terminal on the read-only Claude Code session the workbench's shell runs
 * (tools/workbench/src/claude.rs). The session starts when the window opens, so it is ready on the first visit. The page gives the shell
 * the terminal's size, an output channel and what is typed, never a program or an argument: those are tools/workbench/claude-tab.json.
 * One xterm.js terminal (vendored in tools/workbench/vendor/, served at /vendor/, loaded on demand) lives as long as the page: the tab
 * mounts it into the element it is given and owns nothing else of the window (the pane-ready rule, G-B9), so switching tabs keeps it. It
 * takes the app's colours and follows a change of theme. In a plain browser app.js shows the tab's one line instead; nothing here runs.
 */
"use strict";
(function () {
  const D = () => window.FreyjaDesktop;
  const C = { term: null, fit: null, host: null, opened: false, chan: null, state: "off", info: null, problem: null, exit: null, sent: null,
    pane: null, loading: null };
  const LIVE = new Set(["starting", "running"]); // states in which what is typed goes to the session (ConPTY's first cursor query included)

  function script(src) {
    return new Promise((res, rej) => {
      const s = document.createElement("script");
      s.src = src;
      s.onload = res;
      s.onerror = () => rej(new Error(src + " did not load"));
      document.head.append(s);
    });
  }
  function xterm() { // relative: the page is served at /, so these are /vendor/...
    if (!C.loading) {
      C.loading = (async () => {
        if (!document.querySelector('link[href="vendor/xterm.css"]')) {
          const l = document.createElement("link");
          l.rel = "stylesheet";
          l.href = "vendor/xterm.css";
          document.head.append(l);
        }
        if (!window.Terminal) await script("vendor/xterm.js");
        if (!window.FitAddon) await script("vendor/addon-fit.js");
      })();
      C.loading.catch(() => { C.loading = null; });
    }
    return C.loading;
  }

  /* ---- colours: the app's own, read from its CSS variables */
  function theme() {
    const cs = getComputedStyle(document.documentElement);
    const v = (n) => cs.getPropertyValue(n).trim();
    const bg = v("--bg");
    const t = { background: bg, foreground: v("--ink"), cursor: v("--accent"), cursorAccent: bg, selectionBackground: v("--line") };
    if (light(bg)) Object.assign(t, { white: "#6b6a64", brightWhite: "#3a3935", yellow: "#8a6d00", brightYellow: "#7a5f00" }); // legible on paper
    return t;
  }
  function light(hex) {
    const m = /^#([0-9a-f]{6})$/i.exec(hex);
    if (!m) return false;
    const n = parseInt(m[1], 16);
    return 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255) > 140;
  }
  function retheme() { if (C.term) C.term.options.theme = theme(); }

  function make() {
    const mono = getComputedStyle(document.documentElement).getPropertyValue("--mono").trim();
    C.term = new window.Terminal({ fontFamily: mono || "Consolas, monospace", fontSize: 13, cursorBlink: true, scrollback: 10000, theme: theme() });
    C.fit = new window.FitAddon.FitAddon();
    C.term.loadAddon(C.fit);
    C.term.onData((data) => { if (LIVE.has(C.state)) D().invoke("claude_write", { data }).catch(() => {}); });
    C.term.onResize(({ cols, rows }) => tell(cols, rows));
    C.host = document.createElement("div");
    C.host.className = "claude-host";
    new ResizeObserver(() => requestAnimationFrame(fit)).observe(C.host); // next frame: a fit inside the observer would loop it
    new MutationObserver(retheme).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", retheme);
  }
  function tell(cols, rows) {
    if (C.state !== "running" || (C.sent && C.sent.cols === cols && C.sent.rows === rows)) return;
    C.sent = { cols, rows };
    D().invoke("claude_resize", { size: C.sent }).catch(() => {});
  }
  function fit() { // only while the terminal is on screen: a detached one would measure as two columns
    if (!C.fit || !C.opened || !C.host.isConnected || C.host.clientWidth < 40 || C.host.clientHeight < 40) return;
    try { C.fit.fit(); } catch (e) { /* not measurable yet */ }
  }
  function guess() { // before the first visit: about the size the tab will give it
    return { cols: Math.max(40, Math.floor((window.innerWidth - 80) / 7.8)), rows: Math.max(10, Math.floor((window.innerHeight - 170) / 17)) };
  }

  /* ---- the session */
  async function start() {
    C.state = "starting";
    C.info = null;
    C.problem = null;
    C.exit = null;
    show();
    try {
      await xterm();
      if (!C.term) make();
      if (!C.opened) { const g = guess(); C.term.resize(g.cols, g.rows); }
      if (C.chan) C.chan.close();
      const chan = D().channel((m) => receive(chan, m));
      C.chan = chan;
      C.sent = { cols: C.term.cols, rows: C.term.rows };
      const info = await D().invoke("claude_start", { size: C.sent, output: chan.arg });
      if (chan !== C.chan) return; // a newer start took over
      C.info = info || {};
      C.state = C.info.state === "missing" ? "missing" : "running";
      if (C.state === "running") { fit(); tell(C.term.cols, C.term.rows); }
    } catch (e) {
      C.state = "error";
      C.problem = String((e && e.message) || e);
    }
    show();
  }
  function receive(chan, m) {
    if (chan !== C.chan || !m) return;
    if (m.kind === "data") C.term.write(m.text);
    else if (m.kind === "exit") { C.state = "ended"; C.exit = m.code; show(); }
  }
  async function renew() {
    C.state = "off";
    try { await D().invoke("claude_stop"); } catch (e) { /* it ends with the window anyway */ }
    if (C.term) C.term.reset();
    await start();
  }

  /* ---- the tab */
  function render(main, r, live, kit) {
    const { h, add, section, pageHead } = kit;
    const status = h("span", { class: "claude-status" });
    const again = h("button", { type: "button", class: "claude-new", title: "End this session and start another" }, "New session");
    again.addEventListener("click", renew);
    const body = h("div", { class: "claude-body" });
    add(main, section("sec-pane sec-claude", pageHead("Claude", null, h("div", { class: "claude-bar" }, status, again)), body));
    C.pane = { status, body, h };
    show();
  }
  function show() {
    const p = C.pane;
    if (!p || !p.body.isConnected) return;
    const said = {
      off: "", starting: "Starting the session…",
      running: "Read-only session (Read, Grep, Glob): " + ((C.info && C.info.command) || ""),
      ended: "The session ended" + (C.exit === null || C.exit === undefined ? "" : " (exit " + C.exit + ")") + ". New session starts another.",
      missing: "No session: Claude Code was not found.", error: "The session did not start.",
    }[C.state];
    p.status.textContent = said || "";
    if (C.state === "missing") {
      p.body.replaceChildren(p.h("p", { class: "claude-missing" }, (C.info && C.info.install) || "Claude Code was not found."));
      return;
    }
    if (C.state === "error") {
      p.body.replaceChildren(p.h("p", { class: "claude-problem" }, "The shell said: " + C.problem));
      return;
    }
    if (!C.host) return;
    if (C.host.parentNode !== p.body) p.body.replaceChildren(C.host);
    if (!C.opened) { C.term.open(C.host); C.opened = true; }
    requestAnimationFrame(() => { fit(); C.term.focus(); });
  }

  window.FreyjaClaude = Object.freeze({ start, render, term: () => C.term });
})();
