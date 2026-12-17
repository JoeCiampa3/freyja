/*
 * The app's interface (docs/briefs/architecture/thread-viewer-brief1.md). No build step, no framework: marked for Markdown (served from
 * tools/roadmap/viewer/), FreyjaLogic (logic.js) for everything pure. It reads the /api/ui/ routes; its write-shaped calls are
 * POST /api/ui/open (asks the editor to open a tracked file) and, since workbench brief 1 (T3), POST /api/ui/action and its stop (starts or
 * ends one fy command of the server's fixed list). In the workbench's window the Claude tab (static/claude.js) also calls the shell's four
 * terminal commands, which take the terminal's size and what is typed (T5). HTML is built from data only through FreyjaLogic.renderMarkdown, assigned at
 * one site (mdEl), and DOM construction (textContent, createElement).
 *
 * Each section renders into the element it is given and owns nothing of the window beyond it; state lives in the hash. Setting
 * window.FREYJA_TEST before this file loads defines the helpers on window.FreyjaUI and does not boot the page.
 */
"use strict";
(function () {
  const L = window.FreyjaLogic;
  const $ = (id) => document.getElementById(id);
  const TOKEN = (document.querySelector('meta[name="freyja-token"]') || {}).content || "";
  const PEEK_MS = 300; // hover delay before a peek card opens (the brief)
  const S = { index: null, known: { ids: {}, paths: new Set(), dirs: new Set() }, route: null, peeks: new Map(), live: "connecting", problems: [], serverGone: false,
    gAt: 0, renderSeq: 0, lastSeen: null, firstPaintMs: null };

  /* ---------------------------------------------------------------- the desktop shell (workbench brief 1, T1) */
  // The one place the page asks whether it runs inside the workbench's shell (tools/workbench): Tauri's webview defines its two globals on
  // every page it loads, whatever the origin, and a browser defines neither. Panes that need the shell ask FreyjaDesktop.isDesktop(), and
  // reach it through invoke and channel. The shell allows only the Claude tab's four commands, and only from this server's origin (T5:
  // tools/workbench/claude-tab-capability.json). channel(fn) is an output channel for a command: `arg` is what Tauri's Channel serializes
  // as, fn gets each message in order (Tauri hands each by eval, in order), and close() stops it.
  const TAURI = window.isTauri === true ? window.__TAURI_INTERNALS__ || null : null;
  const DESKTOP = !!TAURI;
  window.FreyjaDesktop = Object.freeze({
    isDesktop: () => DESKTOP,
    invoke: (cmd, args) => DESKTOP ? TAURI.invoke(cmd, args) : Promise.reject(new Error("this runs in the workbench's window only")),
    channel: (fn) => {
      let open = true;
      const id = TAURI.transformCallback((m) => { if (open && m && !m.end) fn(m.message); });
      return { arg: "__CHANNEL__:" + id, close: () => { open = false; if (TAURI.unregisterCallback) TAURI.unregisterCallback(id); } };
    },
  });
  if (DESKTOP) document.documentElement.dataset.desktop = "1";

  /* ---------------------------------------------------------------- small helpers */
  function pref(key, value) { // per-viewer conveniences only; the page works without storage
    try {
      if (value === undefined) return localStorage.getItem("freyja." + key);
      if (value === null) localStorage.removeItem("freyja." + key); else localStorage.setItem("freyja." + key, String(value));
    } catch (e) { /* storage blocked */ }
    return null;
  }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") e.className = v;
      else if (k === "text") e.textContent = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? "" : v);
    }
    return add(e, ...kids);
  }
  function add(parent, ...kids) { // Element.append(null) would write the word "null"
    for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) parent.append(c.nodeType ? c : document.createTextNode(String(c)));
    return parent;
  }
  async function api(url, opts) {
    let r;
    try { r = await fetch(url, opts); } catch (e) { serverGone(); throw e; }
    let body = null;
    try { body = await r.json(); } catch (e) { body = null; }
    return { status: r.status, ok: r.ok, body };
  }
  function toast(msg, isError) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.toggle("err", !!isError);
    t.onclick = () => t.classList.remove("show");
    t.classList.add("show");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => t.classList.remove("show"), isError ? 12000 : 2200);
  }
  function copyText(text) {
    const done = () => toast("Copied " + (text.length > 60 ? text.slice(0, 57) + "…" : text));
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(text).then(done, () => fallback());
    } catch (e) { /* fall through */ }
    return fallback();
    function fallback() {
      const ta = h("textarea", { style: "position:fixed;left:-9999px;top:0" });
      ta.value = text;
      document.body.append(ta);
      ta.select();
      try { document.execCommand("copy"); done(); } catch (e) { toast("Could not copy", true); }
      ta.remove();
    }
  }
  function copyButton(text, what) {
    return h("button", { class: "copy", type: "button", title: "Copy " + (what || text), "aria-label": "Copy " + (what || text), "data-copy": text,
      onclick: (ev) => { ev.preventDefault(); ev.stopPropagation(); copyText(text); ev.currentTarget.classList.add("done"); const b = ev.currentTarget; setTimeout(() => b.classList.remove("done"), 900); } }, "⧉");
  }
  function cmd(text) { return h("span", { class: "cmd" }, h("span", { text }), copyButton(text, "the command")); }
  function statusPill(status) {
    const i = L.statusInfo(status);
    return i ? h("span", { class: "pill s-" + i.cls, title: i.label }, i.glyph + " " + i.label) : null;
  }
  const KIND_TITLE = { // CONVENTIONS section 2, "Kinds of tracked file"
    authored: "authored: written by a person and edited by hand",
    event: "event: written once by a tool, never regenerated and never edited",
    imported: "imported: taken in from outside the repo, its source recorded beside it",
    unmarked: "unmarked: no banner, kinds-table pattern or authored or generated directory row covers this file",
  };
  function kindBadge(kind, banner) {
    return h("span", { class: "kind " + kind, title: kind === "generated" ? "generated" + (banner && banner.tool ? " by " + banner.tool : "") + ": never edit by hand" : KIND_TITLE[kind] || kind }, kind);
  }
  function hrefFor(seg) {
    if (seg.t === "addr") return L.routeFormat({ name: "address", address: seg.address });
    if (seg.t === "path") return L.routeFormat({ name: "files", path: seg.path });
    if (seg.kind === "node") return "/roadmap/#/node/" + encodeURIComponent(seg.id);
    return null; // other ids: the peek supplies the page (its href), fetched on demand
  }
  /** One linked reference: an id, a path or an address, with its hover peek and a copy button. */
  function refEl(seg, label) {
    const key = seg.t === "addr" ? seg.address : seg.t === "path" ? seg.path : seg.id;
    const cls = "ref k-" + (seg.t === "id" ? seg.kind : seg.t);
    let el;
    if (seg.t === "id" && !seg.found) el = h("span", { class: cls + " missing", tabindex: "0", "data-peek": key }, label || seg.s);
    else el = h("a", { class: cls, href: hrefFor(seg) || "#", "data-peek": key, "data-lazy": hrefFor(seg) ? null : "1" }, label || seg.s);
    return h("span", { class: "refw" }, el, copyButton(key));
  }
  function linkText(text) {
    const frag = document.createDocumentFragment();
    for (const seg of L.findLinks(text, S.known)) frag.append(seg.t === "text" ? document.createTextNode(seg.s) : refEl(seg));
    return frag;
  }
  const SKIP = new Set(["PRE", "A", "BUTTON", "SCRIPT", "STYLE", "TEXTAREA", "INPUT", "SELECT"]);
  /** Link every id, path and address in the text under root: not inside fenced code (PRE), links or controls; inline code is linked. */
  function linkify(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(n) {
        for (let p = n.parentNode; p && p !== root.parentNode; p = p.parentNode) if (SKIP.has(p.nodeName) || (p.classList && p.classList.contains("refw"))) return NodeFilter.FILTER_REJECT;
        return /[a-z]/i.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
      },
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const n of nodes) {
      const segs = L.findLinks(n.nodeValue, S.known);
      if (segs.some((s) => s.t !== "text")) n.replaceWith(linkText(n.nodeValue));
    }
    return root;
  }
  /** Rendered Markdown: the one place HTML built from data enters the page. */
  function mdEl(src, base, self) {
    const out = L.renderMarkdown(src, { base, known: S.known, self });
    const div = document.createElement("div");
    div.className = "md";
    div.innerHTML = out.html; // FreyjaLogic.renderMarkdown escapes raw HTML and rewrites every link; nothing else is assigned as HTML
    linkify(div);
    return { el: div, toc: out.toc, broken: out.broken };
  }
  function tocEl(toc, minCount) {
    if (!toc || toc.length < (minCount || 3)) return null;
    return h("nav", { class: "toc", "aria-label": "Contents" }, h("h2", { class: "sec" }, "Contents"),
      toc.filter((t) => t.level >= 1 && t.level <= 4).map((t) => h("a", { class: "l" + t.level, href: selfHeading(t.slug), title: t.text }, t.text)));
  }
  function selfHeading(slug) { const r = Object.assign({}, S.route || { name: "home" }); delete r.at; r.h = slug; return L.routeFormat(r); }
  function scrollToHeading(root, slug) {
    const el = root.querySelector("#h-" + CSS.escape(slug));
    if (el) { el.scrollIntoView({ block: "start" }); el.classList.add("hl"); setTimeout(() => el.classList.remove("hl"), 1600); }
  }
  function section(cls, ...kids) { return h("div", { class: "page " + cls }, ...kids); }
  function pageHead(title, sub, ...extra) { return h("header", null, h("h1", null, title), sub ? h("div", { class: "sub" }, sub) : null, ...extra); }
  function banner(text, info) { return h("div", { class: "banner" + (info ? " info" : "") }, text); }
  function setBanners() {
    const b = $("banners");
    b.replaceChildren();
    add(b, S.problems.map((p) => banner(p)), S.serverGone ? banner(DESKTOP
      ? "The server stopped answering. Close this window and start the workbench again with python tools/fy workbench."
      : "The server stopped answering. Start it again with python tools/fy ui; this page reconnects on its own.") : null);
  }
  function serverGone() { if (!S.serverGone) { S.serverGone = true; setLive("off"); setBanners(); } }

  /* ---------------------------------------------------------------- the peek card */
  let peekTimer = null, hideTimer = null, peekFor = null;
  async function peekData(key) {
    if (S.peeks.has(key)) return S.peeks.get(key);
    const p = api("/api/ui/peek?id=" + encodeURIComponent(key)).then((r) => r.body);
    S.peeks.set(key, p);
    return p;
  }
  function showPeek(el) {
    const key = el.getAttribute("data-peek");
    peekFor = el;
    peekData(key).then((d) => {
      if (peekFor !== el || !d) return;
      const card = $("peek");
      const info = L.statusInfo(d.status);
      card.className = d.found ? "" : "missing";
      card.replaceChildren();
      add(card,
        h("div", { class: "pk-kind" }, (d.kind || "name") + (d.found ? "" : ": not found")),
        h("div", { class: "pk-id" }, d.id, copyButton(d.id)),
        h("div", { class: "pk-title" }, d.title),
        info ? statusPill(d.status) : null,
        d.facts && d.facts.length ? h("dl", { class: "kv" }, d.facts.map(([k, v]) => [h("dt", null, k), h("dd", null, linkText(String(v)))])) : null,
        h("div", { class: "pk-foot" }, d.found ? "Click to open" : "Nothing in the repo has this name",
          /#\//.test(key) ? [" · ", h("a", { href: L.routeFormat({ name: "impact", a: key }) }, "what depends on this?")] : null));
      if (el.getAttribute("data-lazy") === "1" && d.href) el.setAttribute("href", d.href);
      card.hidden = false;
      const r = el.getBoundingClientRect(), w = card.offsetWidth, hh = card.offsetHeight;
      let x = Math.min(r.left, window.innerWidth - w - 10), y = r.bottom + 6;
      if (y + hh > window.innerHeight - 8) y = Math.max(8, r.top - hh - 6);
      card.style.left = Math.max(8, x) + "px";
      card.style.top = y + "px";
    });
  }
  function hidePeek() { clearTimeout(peekTimer); peekFor = null; $("peek").hidden = true; }
  function peekTarget(t) { return t && t.closest ? t.closest("[data-peek]") : null; }
  function wirePeeks() {
    document.addEventListener("mouseover", (ev) => {
      const el = peekTarget(ev.target);
      if (ev.target.closest && ev.target.closest("#peek")) { clearTimeout(hideTimer); return; }
      if (!el) return;
      clearTimeout(hideTimer); clearTimeout(peekTimer);
      peekTimer = setTimeout(() => showPeek(el), PEEK_MS);
    });
    document.addEventListener("mouseout", (ev) => {
      const el = peekTarget(ev.target);
      if (!el && !(ev.target.closest && ev.target.closest("#peek"))) return;
      clearTimeout(peekTimer);
      clearTimeout(hideTimer);
      hideTimer = setTimeout(hidePeek, 220);
    });
    document.addEventListener("focusin", (ev) => { const el = peekTarget(ev.target); if (el) { clearTimeout(peekTimer); peekTimer = setTimeout(() => showPeek(el), PEEK_MS); } });
    document.addEventListener("focusout", (ev) => { if (peekTarget(ev.target)) hidePeek(); });
    document.addEventListener("click", async (ev) => { // a lazily linked id opens the page its peek names
      const a = ev.target.closest && ev.target.closest("a[data-lazy='1']");
      if (!a || a.getAttribute("href") !== "#") return;
      ev.preventDefault();
      const d = await peekData(a.getAttribute("data-peek"));
      if (d && d.href) location.href = d.href;
    });
  }

  /* ---------------------------------------------------------------- top bar, theme, keys, live */
  const THEMES = ["system", "light", "dark", "black"]; // black: the true dark theme (memo 122)
  const THEME_ICON = { light: "☀", dark: "☾", black: "●" };
  function applyTheme(t) {
    const q = new URLSearchParams(location.search).get("theme"); // for captures
    const v = THEME_ICON[q] ? q : t;
    if (THEME_ICON[v]) document.documentElement.dataset.theme = v; else delete document.documentElement.dataset.theme;
    $("theme").textContent = THEME_ICON[v] || "◐";
    $("theme").title = "Theme: " + (THEME_ICON[v] ? v : "follows the system") + " (click to change: system, light, dark, black)";
  }
  function cycleTheme() {
    const cur = pref("theme") || "system";
    const next = THEMES[(THEMES.indexOf(cur) + 1) % THEMES.length];
    pref("theme", next === "system" ? null : next);
    applyTheme(next);
  }
  function setLive(state) {
    S.live = state;
    const el = $("live");
    el.className = state === "on" ? "on" : state === "off" ? "off" : "";
    el.querySelector("span").textContent = state === "on" ? "live" : state === "off" ? "offline" : "connecting";
  }
  function typing(t) { return t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable); }
  // The workbench's panes (workbench brief 1, T2), the bar's second group (#panes), in its order. Each is opened by g plus a letter no other
  // tab takes; they have no digit. shell: the pane needs the desktop shell, and in a plain browser says so in one line (G-A4). task: the
  // brief's task that builds the pane, which the pane names until it lands.
  const PANES = [
    { name: "cad", label: "CAD", key: "c", task: "T9" },
    { name: "sim", label: "Sim", key: "s", task: "T8" },
    { name: "claude", label: "Claude", key: "k", task: "T5", shell: true },
    { name: "pickers", label: "Pickers", key: "p", task: "T10" },
    { name: "spine", label: "Spine", key: "v", task: "spine-model brief 1, T5" },
  ];
  // Every tab has a key (memo 122): a digit in the bar's order, and g plus a letter. Tools (9, g o) opens its menu.
  const TABKEYS = [["1", "h", "#/home"], ["2", "r", "/roadmap/"], ["3", "t", "#/thread"], ["4", "b", "#/body"], ["5", "l", "#/library/decisions"],
    ["6", "f", "#/files"], ["7", "a", "#/agents"], ["8", "m", "#/harmonia"], ["9", "o", null], ...PANES.map((p) => [null, p.key, "#/" + p.name])];
  function goTab(to) {
    if (to === null) { const m = $("toolsmenu"); m.open = true; const a = m.querySelector("a"); if (a) a.focus(); }
    else if (to.startsWith("/")) location.href = to;
    else location.hash = to;
  }
  function tabTitles() {
    for (const a of document.querySelectorAll("#nav > a, #panes > a")) {
      const k = TABKEYS.find((t) => t[2] === a.getAttribute("href"));
      if (k) a.title = a.textContent + ": " + (k[0] ? k[0] + " or " : "") + "g " + k[1];
    }
    const t = $("toolsmenu") && $("toolsmenu").querySelector("summary");
    if (t) t.title = "Tools: 9 or g o";
  }
  function onKey(ev) {
    if (ev.ctrlKey || ev.metaKey || ev.altKey || ev.defaultPrevented) return; // a focused control that took the key keeps it (the body's 3 is a view)
    if (ev.target && ev.target.closest && ev.target.closest(".xterm")) return; // a terminal keeps every key, Escape included (the Claude tab, T5)
    if (ev.key === "Escape") {
      hidePeek();
      $("keys").hidden = true;
      if (typing(ev.target)) ev.target.blur();
      return;
    }
    if (typing(ev.target)) return;
    if (ev.key === "/") { ev.preventDefault(); $("q").focus(); $("q").select(); return; }
    if (ev.key === "?") { $("keys").hidden = !$("keys").hidden; return; }
    const taken = () => { ev.preventDefault(); ev.stopImmediatePropagation(); }; // a tab key is no page's key too (page listeners come later)
    if (ev.key === "`") { taken(); openDock($("dock").hidden); return; } // the actions and their log (workbench brief 1, T3)
    if (Date.now() - S.gAt < 1500) {
      S.gAt = 0;
      const t = TABKEYS.find((x) => x[1] === ev.key);
      if (t) { taken(); goTab(t[2]); return; }
    }
    if (ev.key === "g") { S.gAt = Date.now(); taken(); return; }
    const d = TABKEYS.find((x) => x[0] === ev.key);
    if (d) { taken(); goTab(d[2]); }
  }

  /* ---------------------------------------------------------------- the index and the known names */
  async function loadIndex() {
    const r = await api("/api/ui/index");
    if (!r.ok || !r.body) { S.problems = ["The repo index did not load (" + r.status + "): " + ((r.body && r.body.error) || "no answer")]; setBanners(); return; }
    S.index = r.body;
    const dirs = new Set();
    for (const f of r.body.files) { const parts = f.path.split("/"); for (let i = 1; i < parts.length; i++) dirs.add(parts.slice(0, i).join("/")); }
    S.known = { ids: r.body.ids || {}, paths: new Set(r.body.files.map((f) => f.path)), dirs };
    S.fileMeta = new Map(r.body.files.map((f) => [f.path, f]));
    S.problems = (r.body.problems || []).slice();
    setBanners();
  }

  /* ---------------------------------------------------------------- views */
  const VIEWS = {};
  VIEWS.notfound = (main, r) => add(main, section("sec-notfound", pageHead("No such page", h("span", { class: "mono" }, r.hash || "")), h("p", null, h("a", { href: "#/home" }, "Home"))));
  for (const p of PANES) {
    VIEWS[p.name] = (main) => add(main, section("sec-pane sec-" + p.name, pageHead(p.label),
      p.shell && !DESKTOP ? h("p", { class: "needshell" }, "This tab runs in the workbench's window: start it with python tools/fy workbench.")
        : h("p", { class: "empty" }, "Not built yet: workbench brief 1, " + p.task + ".")));
  }
  /* ---------------------------------------------------------------- the Claude tab (workbench brief 1, T5): static/claude.js, handed this page's kit */
  const CLAUDE_KIT = { h, add, section, pageHead };
  const needShell = VIEWS.claude;
  VIEWS.claude = (main, r, live) => DESKTOP && window.FreyjaClaude ? window.FreyjaClaude.render(main, r, live, CLAUDE_KIT) : needShell(main);
  /* ---------------------------------------------------------------- the sim pane (workbench brief 1, T8): static/sim.js, handed this page's kit.
   * act(name, arg) starts one action of the T3 list through the log pane (asking first where the list says to). */
  VIEWS.sim = (main, r, live) => window.FreyjaSim.render(main, r, live, { h, add, api, section, pageHead, banner, pref, act: (name, arg) => startAction(name, arg) });
  /* ---------------------------------------------------------------- the CAD pane (T9): static/cad.js; act() reports each run's exit and lines */
  VIEWS.cad = (main, r, live) => window.FreyjaCad.render(main, r, live, { h, add, api, section, pageHead, banner, act: startAction });
  /* ---------------------------------------------------------------- the Pickers pane (T10): static/pickers.js; act(name, arg, onExit, body) */
  VIEWS.pickers = (main, r, live) => window.FreyjaPickers.render(main, r, live, { h, add, api, section, pageHead, banner, act: startAction });
  /* ---------------------------------------------------------------- the Spine pane (spine-model brief 1, T5): static/spine.js; display only */
  VIEWS.spine = (main, r, live) => window.FreyjaSpine.render(main, r, live, { h, add, api, section, pageHead, banner });

  /* ---------------------------------------------------------------- the actions and their log (workbench brief 1, T3) */
  // The page starts only the fy commands of tools/ui/actions.py's list, and only through POST /api/ui/action. The log pane (#dock) docks at
  // the bottom or the right, starts an action (one that asks for confirmation asks in the pane first), and shows each run's command line,
  // its output line by line as it comes (an EventSource per run), its exit code and, while it runs, Stop.
  const ACT = { list: null, sets: {}, runs: new Map(), order: [], shown: null, timer: null };
  const actionOf = (name) => (ACT.list || []).find((a) => a.name === name) || null;
  const dockSide = () => (pref("dockside") === "right" ? "right" : "bottom");
  function placeDock() {
    const d = $("dock"), right = dockSide() === "right";
    d.classList.toggle("right", right);
    document.body.classList.toggle("dock-right", right && !d.hidden);
    for (const [k, v] of [["dockw", "--dock-w"], ["dockh", "--dock-h"]]) { const n = Number(pref(k)); if (n > 0) document.body.style.setProperty(v, n + "px"); }
  }
  function openDock(open) {
    const d = $("dock");
    d.hidden = !open;
    pref("dock", open ? "1" : null);
    if (open && !d.firstChild) buildDock();
    placeDock();
    if (open && !ACT.list) loadActions();
  }
  function buildDock() {
    const grip = h("div", { class: "grip", title: "Drag to resize" });
    add($("dock"), grip,
      h("div", { class: "dockbar" }, h("b", null, "Actions"),
        h("select", { id: "actpick", "aria-label": "Action", onchange: () => { fillArg(); confirmBox(null); } }),
        h("select", { id: "actarg", "aria-label": "Argument", hidden: true, onchange: () => confirmBox(null) }),
        h("button", { type: "button", id: "actrun", onclick: askRun }, "Run"),
        h("span", { id: "actconfirm", hidden: true }), h("span", { id: "actnote", role: "status" }), h("span", { class: "spring" }),
        h("button", { type: "button", id: "dockside", title: "Dock at the right or at the bottom", "aria-label": "Dock at the other side",
          onclick: () => { pref("dockside", dockSide() === "right" ? null : "right"); placeDock(); } }, "⇄"),
        h("button", { type: "button", id: "dockclose", title: "Close (`)", "aria-label": "Close the log", onclick: () => openDock(false) }, "×")),
      h("div", { class: "dockbody" }, h("ul", { id: "actruns", "aria-label": "Runs" }),
        h("div", { id: "actview" }, h("p", { class: "empty" }, "No action has run from this page yet. Pick one above."))));
    grip.addEventListener("pointerdown", (ev) => {
      ev.preventDefault();
      const right = dockSide() === "right";
      const move = (e) => {
        const want = right ? innerWidth - e.clientX : innerHeight - e.clientY;
        const v = Math.round(Math.max(right ? 300 : 120, Math.min(want, right ? innerWidth - 360 : innerHeight - 180)));
        document.body.style.setProperty(right ? "--dock-w" : "--dock-h", v + "px");
        pref(right ? "dockw" : "dockh", v);
      };
      const up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); };
      addEventListener("pointermove", move); addEventListener("pointerup", up);
    });
    ACT.timer = setInterval(() => { const run = ACT.runs.get(ACT.shown); if (run && runState(run) === "running" && !$("dock").hidden) renderHead(run); }, 1000);
  }
  async function loadActions() {
    const r = await api("/api/ui/actions");
    if (!r.ok || !r.body) { dockNote("The list of actions did not load (" + r.status + ")."); return; }
    ACT.list = r.body.actions;
    ACT.sets = r.body.sets || {};
    for (const doc of (r.body.runs || []).slice().reverse()) if (!ACT.runs.has(doc.id)) addRun(doc); // this server's earlier runs, followed when shown
    const pick = $("actpick");
    pick.replaceChildren();
    for (const g of [...new Set(ACT.list.map((a) => a.group))]) add(pick, h("optgroup", { label: g }, ACT.list.filter((a) => a.group === g).map((a) => h("option", { value: a.name }, a.command))));
    fillArg();
  }
  function fillArg() {
    const a = actionOf($("actpick").value), sel = $("actarg");
    sel.replaceChildren();
    sel.hidden = !(a && a.arg);
    if (a && a.arg) {
      const members = ACT.sets[a.arg] || [];
      add(sel, members.length ? members.map((m) => h("option", { value: m }, m)) : h("option", { value: "" }, "no " + a.arg + " in this repo"));
    }
  }
  function dockNote(text) { const n = $("actnote"); if (n) n.textContent = text || ""; }
  function askRun() {
    const a = actionOf($("actpick").value);
    if (!a) return;
    const arg = a.arg ? $("actarg").value : undefined;
    if (a.arg && !arg) return;
    if (a.confirm) confirmBox(a, arg); else runAction(a.name, arg, false);
  }
  function confirmBox(a, arg, onExit, body) {
    const box = $("actconfirm");
    if (!box) return;
    box.replaceChildren();
    box.hidden = !a;
    if (!a) return;
    add(box, h("span", null, a.command.replace("<" + a.arg + ">", arg || "") + " writes " + a.writes + "."),
      h("button", { type: "button", class: "go", onclick: () => { confirmBox(null); runAction(a.name, arg, true, onExit, body); } }, "Run it"),
      h("button", { type: "button", onclick: () => confirmBox(null) }, "Cancel"));
  }
  // A pane's button: the same path as the log pane's Run; onExit({code, stopped, lines, command} or {error}). body: the one JSON document an
  // action with a body takes (envelope.landmarks, T10), which the server validates before the command starts.
  async function startAction(name, arg, onExit, body) {
    openDock(true);
    if (!ACT.list) await loadActions();
    const a = actionOf(name);
    if (!a) { dockNote("No action " + name + " in the list."); if (onExit) onExit({ error: "no action " + name }); return; }
    if (a.confirm) confirmBox(a, arg, onExit, body); else runAction(a.name, arg, false, onExit, body);
  }
  async function runAction(name, arg, confirmed, onExit, body) {
    openDock(true);
    dockNote("");
    const req = { name };
    if (arg !== undefined) req.arg = arg;
    if (confirmed) req.confirmed = true;
    if (body !== undefined) req.body = body;
    const r = await api("/api/ui/action", { method: "POST", headers: { "Content-Type": "application/json", "X-Roadmap-Token": TOKEN }, body: JSON.stringify(req) });
    if (!r.ok || !r.body || !r.body.id) { const msg = (r.body && r.body.error) || "refused (" + r.status + ")"; dockNote(msg); toast(msg, true); if (onExit) onExit({ error: msg }); return null; }
    const run = addRun(r.body);
    if (onExit) run.watchers = (run.watchers || []).concat(onExit);
    showRun(run.doc.id);
    return run;
  }
  function addRun(doc) {
    if (ACT.runs.has(doc.id)) return ACT.runs.get(doc.id);
    const run = { doc, lines: [], dropped: 0, code: doc.code, stopped: !!doc.stopped, es: null, t0: Date.now() - (doc.seconds || 0) * 1000, t1: null };
    if (run.code !== null && run.code !== undefined) run.t1 = Date.now();
    ACT.runs.set(doc.id, run);
    ACT.order.unshift(doc.id);
    renderRuns();
    return run;
  }
  function runState(run) { return run.code === null || run.code === undefined ? "running" : run.stopped ? "stopped" : run.code === 0 ? "ok" : "bad"; }
  function follow(run) {
    if (run.es || typeof EventSource !== "function") return;
    const es = new EventSource("/api/ui/action/" + encodeURIComponent(run.doc.id) + "/events");
    run.es = es;
    const data = (ev) => { try { return JSON.parse(ev.data); } catch (e) { return {}; } };
    es.addEventListener("line", (ev) => { const t = String(data(ev).text); run.lines.push(t); if (ACT.shown === run.doc.id) appendLine(t); });
    es.addEventListener("dropped", (ev) => { run.dropped += data(ev).lines || 0; if (ACT.shown === run.doc.id) showRun(run.doc.id); });
    es.addEventListener("exit", (ev) => {
      const d = data(ev);
      run.code = d.code; run.stopped = !!d.stopped; run.t1 = run.t1 || Date.now();
      if (typeof es.close === "function") es.close(); // the server ends the stream after exit; EventSource would otherwise reconnect
      renderRuns();
      if (ACT.shown === run.doc.id) renderHead(run);
      for (const f of run.watchers || []) f({ code: run.code, stopped: run.stopped, lines: run.lines.slice(), command: run.doc.argv });
      run.watchers = [];
    });
  }
  function renderRuns() {
    const ul = $("actruns");
    if (!ul) return;
    ul.replaceChildren(...ACT.order.map((id) => {
      const run = ACT.runs.get(id);
      return h("li", null, h("button", { type: "button", class: "st-" + runState(run), "aria-current": id === ACT.shown ? "true" : null, title: run.doc.argv.join(" "),
        onclick: () => showRun(id) }, h("i"), run.doc.name + (run.doc.arg ? " " + run.doc.arg : "")));
    }));
  }
  function showRun(id) {
    const run = ACT.runs.get(id);
    if (!run) return;
    ACT.shown = id;
    const pre = h("pre", { class: "out" });
    if (run.dropped) add(pre, h("span", { class: "muted" }, "(" + run.dropped + " earlier lines are no longer kept by the server)\n"));
    add(pre, run.lines.map((l) => l + "\n").join(""));
    $("actview").replaceChildren(h("div", { class: "runhead" }), pre);
    renderHead(run);
    renderRuns();
    follow(run);
    pre.scrollTop = pre.scrollHeight;
  }
  function appendLine(t) {
    const pre = $("actview") && $("actview").querySelector("pre.out");
    if (!pre) return;
    const atEnd = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 24;
    pre.append(t + "\n");
    if (atEnd) pre.scrollTop = pre.scrollHeight;
  }
  function renderHead(run) {
    const head = $("actview") && $("actview").querySelector(".runhead");
    if (!head) return;
    const st = runState(run), secs = (((run.t1 || Date.now()) - run.t0) / 1000).toFixed(1);
    head.replaceChildren(); // add() skips the null where there is no Stop; replaceChildren would write the word
    add(head, h("code", { class: "cmd" }, run.doc.argv.join(" ")), h("span", { class: "muted" }, "writes " + run.doc.writes),
      h("span", { class: "exit st-" + st }, st === "running" ? "running · " + secs + " s" : (st === "stopped" ? "stopped · " : "") + "exit " + run.code + " · " + secs + " s"),
      st === "running" ? h("button", { type: "button", class: "stop", onclick: () => stopRun(run) }, "Stop") : null);
  }
  async function stopRun(run) {
    const r = await api("/api/ui/action/" + encodeURIComponent(run.doc.id) + "/stop", { method: "POST", headers: { "X-Roadmap-Token": TOKEN } });
    if (!r.ok) toast((r.body && r.body.error) || "Stop failed (" + r.status + ")", true);
  }

  VIEWS.address = async (main, r) => {
    const page = section("sec-address", pageHead("Address", null, h("div", { class: "mono" }, r.address, copyButton(r.address))));
    add(main, page);
    const res = await api("/api/ui/address?a=" + encodeURIComponent(r.address));
    const d = res.body || {};
    const parts = L.addressParts(r.address);
    const kv = h("dl", { class: "kv" });
    add(kv, h("dt", null, "source"), h("dd", null, parts ? linkText(parts.source) : r.address));
    if (parts) add(kv, h("dt", null, "pointer"), h("dd", { class: "mono" }, parts.pointer || "(whole source)"));
    if (d.file) add(kv, h("dt", null, "file"), h("dd", null, h("a", { href: L.routeFormat({ name: "files", path: d.file, at: d.pointer || undefined }) }, d.file),
      d.in_memory ? h("span", { class: "muted" }, " resolved against a fresh in-memory build of the thread, not the file on disk") : null));
    if (d.resolves) {
      add(kv, h("dt", null, "hash"), h("dd", { class: "mono" }, d.hash, copyButton(d.hash, "the hash")));
      add(page, kv, h("h2", { class: "sec", style: "margin-top:16px" }, "Value"),
        "value" in d ? h("div", { class: "val" }, linkText(JSON.stringify(d.value, null, 2))) : h("p", { class: "empty" }, d.value_omitted));
    } else {
      add(page, kv, banner("Does not resolve: " + (d.reason || res.status)));
    }
    add(page, h("h2", { class: "sec", style: "margin-top:18px" }, "What depends on this"),
      h("p", null, h("a", { href: L.routeFormat({ name: "impact", a: r.address }) }, "Its impact and a what-if"), h("span", { class: "muted" }, ", or the command: ")), cmd("python tools/fy thread impact " + r.address));
  };

  function later(title, part, what, links) {
    return (main) => add(main, section("sec-later", pageHead(title, part), h("p", null, what),
      links && links.length ? h("ul", null, links.map(([label, path]) => h("li", null, h("a", { href: L.routeFormat({ name: "files", path }) }, label)))) : null));
  }
  const partB = later("Thread", "Part B of the brief", "This page arrives later in Part B. The generated thread is readable now:",
    [["thread/STATUS.md", "thread/STATUS.md"], ["the dossiers", "thread/dossiers"], ["the records", "thread/records"]]);
  /* ---------------------------------------------------------------- the record page (T10)
   * The dossier, rendered with its links turned into app routes and its Mermaid fence replaced by a small graph of the record's
   * neighbourhood; the authored YAML beside it, labelled, byte for byte; and what a kind adds: a segment's envelope, silhouettes and
   * characterization file; a load case's evidence; a work item's output, consumed addresses by source with their hashes now, and stamps. */
  const SEGMENT_FILES = (name, bilateral) => { // the one statement of the naming rule (data/envelope/README.md's files; the characterization brief's)
    const stem = name + (bilateral ? "_R" : "");
    return { envelope: "data/envelope/" + stem + ".yaml", coronal: "data/envelope/" + stem + "_coronal.png", sagittal: "data/envelope/" + stem + "_sagittal.png",
      characterization: "data/characterization/" + name + ".json" };
  };
  function smallGraph(graph, id) { // the dossier's neighbourhood (the same cap) as a ring round the record, each box a link to its page
    const hood = L.neighbourhood({ edges: graph.edges }, id, FOCUS_CAP), others = hood.nodes.slice(1), n = others.length;
    const W = 640, H = n > 12 ? 420 : 320, cx = W / 2, cy = H / 2, rx = W / 2 - 90, ry = H / 2 - 30;
    const pos = { [id]: [cx, cy] };
    others.forEach((o, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / Math.max(1, n); pos[o] = [cx + rx * Math.cos(a), cy + ry * Math.sin(a)]; });
    const svg = sv("svg", { class: "smallgraph", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "The record's neighbourhood: " + n + " records one relation away" });
    const seen = new Set();
    for (const e of hood.edges) {
      const other = e.from === id ? e.to : e.from, key = other + "|" + e.type;
      if (seen.has(key) || !pos[other]) continue;
      seen.add(key);
      const [x1, y1] = pos[id], [x2, y2] = pos[other];
      svg.append(sv("line", { x1, y1, x2, y2, class: "e" }), sv("text", { x: (x1 * 0.4 + x2 * 0.6), y: (y1 * 0.4 + y2 * 0.6) - 3, class: "et", "text-anchor": "middle" }, e.type));
    }
    for (const o of [id, ...others]) {
      const [x, y] = pos[o], w = Math.min(170, o.length * 6.6 + 14);
      const a = sv("a", { href: L.routeFormat({ name: "record", id: o }), class: "n" + (o === id ? " self" : "") });
      a.append(sv("rect", { x: x - w / 2, y: y - 11, width: w, height: 22, rx: 5 }), sv("text", { x, y: y + 4, "text-anchor": "middle" }, o));
      svg.append(a);
    }
    return h("figure", { class: "smallgraphw" }, svg, hood.more.length ? h("figcaption", { class: "small muted" }, "and " + hood.more.length + " more, listed in Relations above") : null);
  }
  function sv(tag, attrs, ...kids) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined) el.setAttribute(k, String(v));
    for (const k of kids) el.append(typeof k === "string" ? document.createTextNode(k) : k);
    return el;
  }
  VIEWS.record = async (main, r, live) => {
    const [rec, gr] = await Promise.all([api("/api/thread/record/" + encodeURIComponent(r.id)), api("/api/thread/graph")]);
    if (!live()) return;
    if (!rec.ok || !rec.body) {
      add(main, section("sec-record", pageHead("No such record", h("span", { class: "mono" }, r.id)), banner((rec.body && rec.body.error) || "The record did not load (" + rec.status + ")."),
        h("p", null, h("a", { href: L.routeFormat({ name: "thread" }) }, "The thread graph"))));
      return;
    }
    const d = rec.body, derived = d.derived || {}, graph = gr.ok && gr.body ? gr.body.graph : null;
    const work = graph && graph.work_statuses ? graph.work_statuses[d.id] : null;
    const head = pageHead(h("span", null, h("span", { class: "kindw" }, (KIND_WORD[d.kind] || d.kind) + " "), human(d.id)), null,
      h("div", { class: "rid" }, idRef(d.id), " ", statusPill(d.status), work ? [" work ", statusPill(work)] : null),
      h("div", { class: "acts" }, h("a", { href: L.routeFormat({ name: "thread", focus: d.id }) }, "Show on the graph"),
        d.kind === "work_item" ? h("a", { href: L.routeFormat({ name: "why", id: d.id }) }, "Its stale trace") : null,
        derived.output ? h("a", { href: L.routeFormat({ name: "lineage", path: derived.output }) }, "Lineage of its output") : null));
    const page = section("sec-record", head, d.behind ? banner(d.behind.message, true) : null,
      (d.problems || []).map((p) => banner(d.id + ": a validation " + p.level + " (" + p.code + "): " + p.message, p.level !== "error")));
    add(main, page);

    /* what the kind adds, above the dossier */
    const extra = h("div", { class: "recextra" });
    if (d.kind === "segment") {
      const name = d.id.replace(/^seg\./, ""), f = SEGMENT_FILES(name, (derived.sides || []).length === 2);
      const has = (p) => S.known.paths.has(p);
      add(extra, h("section", null, h("h2", { class: "sec" }, "Envelope"),
        has(f.envelope) ? h("p", null, pathRef(f.envelope)) : h("p", { class: "muted" }, "No envelope file at " + f.envelope + "."),
        (has(f.coronal) || has(f.sagittal)) ? h("div", { class: "silh" }, [["coronal", f.coronal], ["sagittal", f.sagittal]].filter(([, p]) => has(p)).map(([v, p]) =>
          h("figure", null, h("img", { src: "/api/ui/file?path=" + encodeURIComponent(p) + "&raw=1", alt: "The " + name + " envelope, " + v + " silhouette" }), h("figcaption", { class: "small" }, pathRef(p))))) : null),
        h("section", null, h("h2", { class: "sec" }, "Characterization"),
          has(f.characterization) ? h("p", null, pathRef(f.characterization), h("span", { class: "muted" }, " (its data view)")) : h("p", { class: "muted" }, "None yet (" + f.characterization + ").")));
    } else if (d.kind === "load_case") {
      const ev = derived.evidence || [];
      add(extra, h("section", null, h("h2", { class: "sec" }, "Evidence ", h("span", { class: "muted" }, "sourcing " + (derived.sourcing || "?"))),
        ev.length ? h("table", { class: "grid" }, h("tr", null, h("th", null, "citation"), h("th", null, "admissible"), h("th", null, "why")),
          ev.map((e) => h("tr", null,
            h("td", null, e.kind === "decision" ? [idRef(e.record), " ", h("a", { class: "mono clause", href: L.routeFormat({ name: "decision", id: e.record, h: String(e.clause || "").split("(")[0] }) }, e.clause || "")] : e.kind === "literature"
              ? [pathRef(e.file), " ", h("a", { href: L.routeFormat({ name: "files", path: e.file, at: String(e.row) }) }, "row " + e.row)] : pathRef(e.path || "")),
            h("td", null, e.admissible ? "yes" : "no"), h("td", { class: "muted" }, linkText(e.reason || "")))))
          : h("p", { class: "muted" }, "No evidence entries.")));
    } else if (d.kind === "work_item") {
      const by = {};
      for (const c of d.consumed || []) (by[c.source || "?"] = by[c.source || "?"] || []).push(c);
      add(extra, h("section", null, h("h2", { class: "sec" }, "Output"), derived.output ? h("p", null, S.known.paths.has(derived.output) ? pathRef(derived.output) : h("span", { class: "mono" }, derived.output)) : h("p", { class: "muted" }, "None declared.")),
        h("section", null, h("h2", { class: "sec" }, "Consumes ", h("span", { class: "muted" }, (d.consumed || []).length + " addresses in " + Object.keys(by).length + " sources")),
          Object.keys(by).sort().map((src) => h("details", { class: "csrc", open: Object.keys(by).length <= 4 ? "" : null },
            h("summary", null, src === "snapshot" ? h("span", { class: "mono" }, "snapshot") : S.known.paths.has(src) ? pathRef(src) : S.known.ids[src] ? idRef(src) : h("span", { class: "mono" }, src), h("span", { class: "muted" }, " " + by[src].length)),
            h("table", { class: "grid" }, h("tr", null, h("th", null, "address"), h("th", null, "hash now")),
              by[src].map((c) => h("tr", null, h("td", null, refEl({ t: "addr", s: c.address, address: c.address })), h("td", { class: "mono" }, c.resolves ? c.hash : "does not resolve"))))))),
        h("section", { class: "wide" }, h("h2", { class: "sec" }, "Stamps ", h("span", { class: "muted" }, String((d.stamps || []).length))),
          (d.stamps || []).length ? h("table", { class: "grid" }, h("tr", null, h("th", null, "stamp"), h("th", null, "time"), h("th", null, ""), h("th", null, "by"), h("th", null, "note")),
            d.stamps.map((s) => h("tr", null, h("td", null, pathRef(s.file)), h("td", { class: "nowrap" }, s.time), h("td", null, [s.baseline ? "baseline" : "", s.pinned ? " pinned" : ""].join("").trim()),
              h("td", null, s.by || ""), h("td", null, linkText(s.note || ""))))) : h("p", { class: "muted" }, "Never stamped.")));
    }

    /* the generated dossier and the authored record, side by side */
    let src = d.dossier || "";
    const bannerLine = /^<!--\s*([\s\S]*?)\s*-->\s*/.exec(src);
    if (bannerLine) src = src.slice(bannerLine[0].length);
    src = src.replace(/^# .*\n/, "").replace(/```mermaid\n[\s\S]*?```\n?/, "");
    const md = d.dossier !== null ? mdEl(src, "thread/dossiers/", (s) => L.routeFormat({ name: "record", id: d.id, h: s })) : null;
    if (md) {
      for (const a of md.el.querySelectorAll("a[href]")) { // a dossier links to another dossier: send it to that record's page
        const m = /^#\/files\/thread%2Fdossiers%2F([^?]+)\.md$/.exec(a.getAttribute("href"));
        if (m) { a.setAttribute("href", L.routeFormat({ name: "record", id: decodeURIComponent(m[1]) })); a.setAttribute("data-peek", decodeURIComponent(m[1])); }
      }
      const nb = md.el.querySelector("#h-neighbourhood");
      if (nb && graph) nb.after(smallGraph(graph, d.id));
      // T19: a References line that names a node's file links the node on the roadmap page too
      const refs = md.el.querySelector("#h-references");
      for (let el = refs && refs.nextElementSibling; el && !/^H[1-6]$/.test(el.tagName); el = el.nextElementSibling) {
        for (const li of el.querySelectorAll("li")) {
          const m = /roadmap\/nodes\/(rm\.[a-z0-9-]+)\.md/.exec(li.textContent);
          if (m) li.append(" ", h("a", { href: "/roadmap/#/node/" + encodeURIComponent(m[1]), class: "small", title: "The node on the roadmap page" }, "on the roadmap"));
        }
      }
    }
    const gen = h("section", { class: "recgen" }, h("h2", { class: "sec" }, "Generated ", h("span", { class: "mono muted" }, d.dossier_file)),
      h("div", { class: "genbanner", role: "note" }, kindBadge("generated", { tool: "tools/thread" }), " ", bannerLine ? bannerLine[1] : "generated by tools/thread (fy thread build)"),
      md ? md.el : h("p", { class: "muted" }, "No dossier: run python tools/fy thread build."),
      derived && Object.keys(derived).length ? h("details", { class: "derivedjson" }, h("summary", null, "The derived document ", h("span", { class: "mono muted" }, d.derived_file)),
        h("pre", { class: "code" }, JSON.stringify(derived, null, 2))) : null);
    const auth = h("section", { class: "recauth" }, h("h2", { class: "sec" }, "Authored ", pathRef(d.file)), kindBadge("authored"), h("pre", { class: "code yaml" }, d.authored));
    add(page, extra.children.length ? extra : null, h("div", { class: "recsplit" }, gen, auth));
    if (r.h) scrollToHeading(page, r.h);
  };
  /* ---------------------------------------------------------------- lineage (T13)
   * #/lineage/<path>: upstream, the work item that writes the file and its consumed addresses by source, through each source that is
   * itself a work item's output (to the server's depth); downstream, the work items consuming it and the generated outputs built from it.
   * Drawn as a left-to-right fan with d3, every box a link; the same facts follow as lists. */
  const LIN = { W: 230, H: 26, GX: 70, GY: 8 };
  function linHref(kind, id, file) {
    if (kind === "work" || (kind === "source" && id && S.known.ids[id] && !id.includes("/"))) return L.routeFormat({ name: "record", id });
    return L.routeFormat({ name: "files", path: file || id });
  }
  function lineageFan(doc) {
    const nodes = new Map(), links = [];
    const node = (key, level, label, kind, href, title) => { if (!nodes.has(key)) nodes.set(key, { key, level, label, kind, href, title }); return key; };
    const centre = node("f|" + doc.path, 0, doc.path, "file", L.routeFormat({ name: "files", path: doc.path }), doc.path);
    const walk = (writers, target, level) => {
      for (const w of writers) {
        const wk = node("w|" + w.work, level, w.work, "work", linHref("work", w.work), w.work + (w.status ? ", work " + w.status : ""));
        links.push([wk, target]);
        for (const s of w.sources) {
          const label = s.source === "snapshot" ? "snapshot" : s.source || "?";
          const sk = node("s|" + label, level - 1, label + "  · " + s.addresses.length, "source", linHref("source", s.source, s.file), s.addresses.length + " address" + (s.addresses.length === 1 ? "" : "es") + " from " + label);
          links.push([sk, wk]);
          if (s.upstream && s.upstream.length) walk(s.upstream, sk, level - 2);
        }
      }
    };
    walk(doc.upstream, centre, -1);
    for (const c of doc.downstream.work) links.push([centre, node("d|" + c.work, 1, c.work + "  · " + c.addresses.length, "work", linHref("work", c.work), c.addresses.length + " address(es) into this file")]);
    for (const o of doc.downstream.outputs) links.push([centre, node("o|" + o.output, 1, o.output, "output", L.routeFormat({ name: "files", path: o.output }), "built from " + o.addresses.length + " address(es) into this file")]);
    const all = [...nodes.values()], minL = Math.min(...all.map((n) => n.level)), cols = {};
    for (const n of all) (cols[n.level] = cols[n.level] || []).push(n);
    const rows = Math.max(...Object.values(cols).map((c) => c.length));
    for (const [lv, list] of Object.entries(cols)) {
      const off = (rows - list.length) * (LIN.H + LIN.GY) / 2;
      list.forEach((n, i) => { n.x = (n.level - minL) * (LIN.W + LIN.GX); n.y = off + i * (LIN.H + LIN.GY); });
    }
    const width = (Math.max(...all.map((n) => n.level)) - minL + 1) * (LIN.W + LIN.GX) - LIN.GX, height = rows * (LIN.H + LIN.GY);
    const wrap = h("div", { class: "fanwrap" });
    if (!window.d3) { add(wrap, h("p", { class: "muted" }, "d3 did not load; the lists below hold the same lineage.")); return wrap; }
    const svg = d3.select(wrap).append("svg").attr("class", "fan").attr("viewBox", `-4 -4 ${width + 8} ${height + 8}`).attr("width", width + 8).attr("height", height + 8)
      .attr("role", "img").attr("aria-label", "The lineage of " + doc.path + ": its inputs to the left, what is built from it to the right");
    const link = d3.linkHorizontal().x((p) => p[0]).y((p) => p[1]);
    svg.append("g").attr("class", "links").selectAll("path").data(links).join("path")
      .attr("d", ([a, b]) => { const p = nodes.get(a), q = nodes.get(b); return link({ source: [p.x + LIN.W, p.y + LIN.H / 2], target: [q.x, q.y + LIN.H / 2] }); });
    const g = svg.append("g").attr("class", "nodes").selectAll("a").data(all).join("a").attr("href", (n) => n.href).attr("class", (n) => "n k-" + n.kind + (n.level === 0 ? " self" : ""));
    g.append("title").text((n) => n.title);
    g.append("rect").attr("x", (n) => n.x).attr("y", (n) => n.y).attr("width", LIN.W).attr("height", LIN.H).attr("rx", 5);
    g.append("text").attr("x", (n) => n.x + 8).attr("y", (n) => n.y + 17).text((n) => (n.label.length > 33 ? "…" + n.label.slice(-32) : n.label));
    return wrap;
  }
  VIEWS.lineage = async (main, r, live) => {
    const page = section("sec-lineage", pageHead(h("span", null, "Lineage ", h("span", { class: "mono" }, r.path)), null, h("div", null, pathRef(r.path))));
    add(main, page);
    const [res, file] = await Promise.all([api("/api/thread/lineage?path=" + encodeURIComponent(r.path)), api("/api/ui/file?path=" + encodeURIComponent(r.path))]);
    if (!live()) return;
    if (!res.ok) { add(page, banner((res.body && res.body.error) || "The lineage did not load (" + res.status + ").")); return; }
    const d = res.body, fd = file.ok ? file.body : {};
    add(page, d.behind ? banner(d.behind.message, true) : null, d.thread_errors ? banner("The thread has " + d.thread_errors + " error(s); work statuses are not derived.") : null);
    if (!d.upstream.length) {
      add(page, h("p", { class: "note" }, "No work item writes this file. ", fd.banner
        ? ["It is generated by ", h("span", { class: "mono" }, fd.banner.tool || "?"), fd.banner.inputs ? [" from ", linkText(fd.banner.inputs)] : null,
          ": its lineage there is the banner's prose, not addresses."]
        : "Its upstream is not recorded as addresses."));
    }
    add(page, lineageFan(d));
    const upList = (writers, depth) => h("ul", null, writers.map((w) => h("li", null, "written by ", idRef(w.work), w.status ? [" ", statusPill(w.status)] : null, ", consuming:",
      h("ul", null, w.sources.map((s) => h("li", null, s.source === "snapshot" ? h("span", { class: "mono" }, "snapshot") : s.file && S.known.paths.has(s.file) && !S.known.ids[s.source] ? pathRef(s.file) : linkText(s.source || "?"),
        h("span", { class: "muted" }, " " + s.addresses.length + " address" + (s.addresses.length === 1 ? "" : "es")), s.cut ? h("span", { class: "muted" }, " (written by a work item; deeper than " + d.depth + ")") : null,
        s.upstream && s.upstream.length ? upList(s.upstream, depth + 1) : null))))));
    add(page, h("section", null, h("h2", { class: "sec" }, "Upstream"), d.upstream.length ? upList(d.upstream, 1) : h("p", { class: "muted" }, "None recorded.")),
      h("section", null, h("h2", { class: "sec" }, "Downstream"),
        h("h3", null, "Work items consuming it ", h("span", { class: "muted" }, String(d.downstream.work.length))),
        d.downstream.work.length ? h("ul", null, d.downstream.work.map((c) => h("li", null, idRef(c.work), h("span", { class: "muted" }, " " + c.addresses.length + " address(es)")))) : h("p", { class: "muted" }, "None."),
        h("h3", null, "Generated outputs built from it ", h("span", { class: "muted" }, String(d.downstream.outputs.length))),
        d.downstream.outputs.length ? h("ul", null, d.downstream.outputs.map((o) => h("li", null, S.known.paths.has(o.output) ? pathRef(o.output) : h("span", { class: "mono" }, o.output),
          h("span", { class: "muted" }, " from " + o.addresses.length + " address(es)")))) : h("p", { class: "muted" }, "None.")));
  };

  /* ---------------------------------------------------------------- impact and what-if (T12)
   * #/impact?a=<address>&edit=<address=YAML value>...: what depends on an address, and what an edit would change, from POST
   * /api/thread/impact (the library's impact and whatif, in process, nothing written). "Show on graph" hands the what-if to the graph page. */
  VIEWS.impact = async (main, r, live) => {
    const page = section("sec-impact", pageHead("Impact and what-if", "What depends on an address, and what an edit would change. Nothing is written: the edits are applied to a copy in memory."));
    add(main, page);
    const addrIn = h("input", { type: "text", class: "mono", value: r.a || "", placeholder: "an address, such as snapshot#/upper_arm_right_length", "aria-label": "Address", size: 70 });
    const editsIn = h("textarea", { class: "mono", rows: 4, cols: 80, placeholder: "one edit per line: address=YAML value", "aria-label": "Edits" });
    editsIn.value = (r.edits || []).join("\n");
    const run = () => {
      const edits = editsIn.value.split("\n").map((x) => x.trim()).filter(Boolean);
      location.hash = L.routeFormat({ name: "impact", a: addrIn.value.trim() || undefined, edits });
    };
    add(page, h("form", { class: "impactform", onsubmit: (ev) => { ev.preventDefault(); run(); } },
      h("label", null, h("span", { class: "sec" }, "Address"), addrIn), h("label", null, h("span", { class: "sec" }, "Edits"), editsIn),
      h("div", null, h("button", { type: "submit" }, "Run"), h("span", { class: "muted small" }, "  The edit lines are parsed by the thread library's own parser."))));
    if (!r.a && !(r.edits || []).length) return;
    const out = h("div", { class: "impactout" }, h("p", { class: "muted" }, "Working…"));
    add(page, out);
    const res = await api("/api/thread/impact", { method: "POST", headers: { "Content-Type": "application/json", "X-Roadmap-Token": TOKEN },
      body: JSON.stringify({ address: r.a || undefined, edits: r.edits && r.edits.length ? r.edits : undefined }) });
    if (!live()) return;
    out.replaceChildren();
    if (!res.ok) { add(out, banner((res.status === 429 ? "Busy: " : res.status === 504 ? "Too slow: " : "") + ((res.body && res.body.error) || res.status))); return; }
    const d = res.body;
    add(out, h("p", { class: "nothing" }, h("b", null, "Nothing is written."), " These are the consequences in memory; the repo is as it was."));
    if (d.impact) {
      const i = d.impact;
      add(out, h("section", null, h("h2", { class: "sec" }, "What depends on ", refEl({ t: "addr", s: i.address, address: i.address })),
        i.errors.length ? banner("The thread has " + i.errors.length + " error(s); work statuses are not derived.") : null,
        h("h3", null, "Work items ", h("span", { class: "muted" }, String(i.work.length))),
        i.work.length ? h("ul", null, i.work.map((w) => h("li", null, idRef(w), " ", h("a", { href: L.routeFormat({ name: "why", id: w }) }, "stale trace")))) : h("p", { class: "muted" }, "None consumes it."),
        h("h3", null, "Generated outputs built from its source ", h("span", { class: "muted" }, String(i.outputs.length))),
        i.outputs.length ? h("ul", { class: "cols" }, i.outputs.map((p) => h("li", null, S.known.paths.has(p) ? pathRef(p) : h("span", { class: "mono" }, p)))) : h("p", { class: "muted" }, "None.")));
    }
    if (d.whatif) {
      const w = d.whatif;
      const sec = h("section", null, h("h2", { class: "sec" }, "What-if: ", w.edits.join("; ")));
      add(out, sec);
      if (w.errors.length) {
        add(sec, banner("The edit would cause " + w.errors.length + " error(s), so nothing would be generated:"), h("ul", null, w.errors.map((e) => h("li", null, h("span", { class: "mono" }, e.code), " ", linkText(e.message)))));
        return;
      }
      const sc = Object.entries(w.status_changes);
      add(sec, h("h3", null, "Work status changes ", h("span", { class: "muted" }, String(sc.length))),
        sc.length ? h("ul", null, sc.map(([id, c]) => h("li", null, idRef(id), " ", statusPill(c.from) || (c.from || "none"), " → ", statusPill(c.to) || (c.to || "none")))) : h("p", { class: "muted" }, "None."),
        h("h3", null, "New warnings ", h("span", { class: "muted" }, String(w.warnings.length))),
        w.warnings.length ? h("ul", null, w.warnings.map((e) => h("li", null, h("span", { class: "mono" }, e.code), " ", linkText(e.message)))) : h("p", { class: "muted" }, "None."),
        h("h3", null, "Outputs that would change ", h("span", { class: "muted" }, String(w.outputs_changed.length))),
        w.outputs_changed.length ? h("ul", { class: "cols" }, w.outputs_changed.map((p) => h("li", null, S.known.paths.has(p) ? pathRef(p) : h("span", { class: "mono" }, p)))) : h("p", { class: "muted" }, "None."),
        h("p", null, h("button", { type: "button", class: "showgraph", onclick: () => {
          try { sessionStorage.setItem(WHATIF_KEY, JSON.stringify(d.graph)); } catch (e) { toast("This browser keeps no session storage, so the graph cannot show the what-if", true); return; }
          location.hash = L.routeFormat({ name: "thread", whatif: "1" });
        } }, "Show on graph"), h("span", { class: "muted small" }, "  the graph lights the what-if; nothing is written")));
    }
  };

  /* ---------------------------------------------------------------- the stale trace (T11)
   * #/thread/<work>/why: what `fy thread why` gives, with each moved address's stamped and current values whole, both hashes, and the
   * commits that touched its source file since the baseline stamp; the stamp history; the command that stamps it, which the page never runs. */
  const stampCommand = (id, derived) => (derived && derived.output && derived.output.startsWith("cad/sidecars/") && derived.of
    ? "python tools/fy cad stamp " + derived.of : "python tools/fy thread stamp " + id);
  function valueEl(v, omitted) { return h("pre", { class: "code" }, omitted ? omitted : v === undefined ? "(no value)" : JSON.stringify(v, null, 2)); }
  VIEWS.why = async (main, r, live) => {
    const [why, rec] = await Promise.all([api("/api/thread/why/" + encodeURIComponent(r.id)), api("/api/thread/record/" + encodeURIComponent(r.id))]);
    if (!live()) return;
    const page = section("sec-why", pageHead(h("span", null, "Stale trace ", h("span", { class: "mono" }, r.id)), null));
    add(main, page);
    if (!why.ok) { add(page, banner((why.body && why.body.error) || "The trace did not load (" + why.status + ")."), why.body && why.body.errors ? h("ul", null, why.body.errors.map((e) => h("li", null, linkText(e.message)))) : null); return; }
    const w = why.body.why, d = rec.ok ? rec.body : {}, derived = d.derived || {}, stamps = d.stamps || [];
    const base = stamps.find((s) => s.baseline);
    add(page, why.body.behind ? banner(why.body.behind.message, true) : null,
      h("p", null, idRef(r.id), " ", statusPill(d.status), " work ", statusPill(w.status), " · ", h("a", { href: L.routeFormat({ name: "record", id: r.id }) }, "its record page"),
        derived.output ? [" · output ", S.known.paths.has(derived.output) ? pathRef(derived.output) : h("span", { class: "mono" }, derived.output)] : null),
      h("p", null, w.moved.length ? w.moved.length + " consumed address" + (w.moved.length === 1 ? " has" : "es have") + " moved since the baseline stamp." :
        w.status === "unstamped" ? "Never stamped: there is no baseline to compare against." : "Nothing has moved since the baseline stamp."),
      w.unsourced && w.unsourced.length ? banner("It consumes unsourced load cases: " + w.unsourced.join(", ")) : null);
    const list = h("div", { class: "movedlist" });
    add(page, list);
    for (const m of w.moved) {
      const box = h("section", { class: "moved" }, h("h2", { class: "sec" }, refEl({ t: "addr", s: m.address, address: m.address })),
        h("div", { class: "vals" },
          h("div", null, h("div", { class: "small muted" }, "stamped ", h("span", { class: "mono" }, m.stamped_hash || "")), valueEl(m.stamped)),
          h("div", null, h("div", { class: "small muted" }, "now ", h("span", { class: "mono" }, m.current_hash || "does not resolve")), valueEl(m.current, m.current_hash ? undefined : "(does not resolve)"))));
      const commits = h("div", { class: "small" }, "Commits since the baseline: loading");
      add(box, commits);
      add(list, box);
      api("/api/ui/address?a=" + encodeURIComponent(m.address)).then(async (ad) => {
        const file = ad.body && ad.body.file;
        if (!file || !live()) { commits.textContent = "No source file for this address."; return; }
        const hi = await api("/api/ui/history?path=" + encodeURIComponent(file));
        if (!live()) return;
        const since = base ? base.time : null; // the stamp id's time (CONVENTIONS section 6), compared as written
        const cs = ((hi.body && hi.body.commits) || []).filter((c) => !since || c.date.slice(0, 16) >= since);
        commits.replaceChildren(h("span", null, "Source ", pathRef(file), ": ", cs.length ? cs.length + " commit" + (cs.length === 1 ? "" : "s") + " since " + (since || "ever") + ":" : "no commit since " + (since || "ever") + " (the change is in the working tree)."),
          cs.length ? h("ul", null, cs.map((c) => h("li", null, h("span", { class: "mono" }, c.hash), " ", h("span", { class: "muted" }, c.date.slice(0, 16).replace("T", " ")), " ", c.author, ": ", linkText(c.subject)))) : null);
      });
    }
    add(page, h("section", null, h("h2", { class: "sec" }, "Stamp it"), h("p", { class: "small muted" }, "When the work has been redone or checked. This page never stamps."), cmd(stampCommand(r.id, derived))),
      h("section", null, h("h2", { class: "sec" }, "Stamps ", h("span", { class: "muted" }, String(stamps.length))),
        base ? h("p", null, "Baseline ", pathRef(base.file), " at " + base.time, base.pinned ? ", pinned" : "") : null,
        stamps.length ? h("table", { class: "grid" }, h("tr", null, h("th", null, "stamp"), h("th", null, "time"), h("th", null, ""), h("th", null, "by"), h("th", null, "note")),
          stamps.map((s) => h("tr", null, h("td", null, pathRef(s.file)), h("td", { class: "nowrap" }, s.time), h("td", null, [s.baseline ? "baseline" : "", s.pinned ? "pinned" : ""].filter(Boolean).join(", ")),
            h("td", null, s.by || ""), h("td", null, linkText(s.note || ""))))) : h("p", { class: "muted" }, "None.")));
  };

  /** On a file that is a work item's output: its work status and, per consumed address, the baseline stamp's hash beside the hash now (T11). */
  function workOutputPanel(list) {
    return list.map((w) => {
      const det = h("details", { class: "workout" });
      if (w.moved) det.open = true;
      add(det, h("summary", null, h("b", null, "Output of "), idRef(w.work), " work ", statusPill(w.status), " · ", w.stamp ? "baseline " + w.stamp + (w.pinned ? " (pinned)" : "") : "never stamped",
        " · " + (w.rows.length - w.moved) + " of " + w.rows.length + " addresses as stamped · ", h("a", { href: L.routeFormat({ name: "why", id: w.work }) }, "its stale trace")),
        h("table", { class: "grid" }, h("tr", null, h("th", null, "address"), h("th", null, "stamped"), h("th", null, "now"), h("th", null, "")),
          w.rows.map((row) => h("tr", null, h("td", null, refEl({ t: "addr", s: row.address, address: row.address })), h("td", { class: "mono small" }, row.stamped || "–"),
            h("td", { class: "mono small" }, row.current || "–"), h("td", { class: "small " + (row.state === "unchanged" ? "same" : "moved") }, row.state)))));
      return det;
    });
  }

  /* the rework count in the top bar (T11): stale, drifted and unknown work, unsourced consumption, budgets OVER, proposed records an active
     work item consumes, thread errors */
  async function loadRework() {
    const res = await api("/api/thread/status");
    const el = $("rework");
    if (!res.ok || !res.body || !res.body.rework_count) { el.hidden = true; return; }
    const c = res.body.rework_count;
    el.hidden = false;
    el.textContent = "rework " + c.total;
    el.classList.toggle("some", c.total > 0);
    el.title = c.work + " stale, drifted or unknown work items · " + c.unsourced_consumption + " unsourced consumptions · " + c.over + " budgets OVER · " +
      c.proposed_consumed + " proposed records active work consumes · " + c.errors + " thread errors";
  }

  /* ---------------------------------------------------------------- the thread graph (T9a, the brief's Amendment 2)
   * One page, two views of the same records: the orrery (the body tree as spiral arms) and Ariadne's thread (the pipeline as one spiral
   * through nine stations), toggled with v and morphing between them. FreyjaLogic lays both out and computes every record's light;
   * window.FreyjaScene (graph-render.js) draws a frame when it is loaded, and the page works through its list without it. The view, the
   * focus and the open edge live in the URL. */
  const KIND_WORD = { segment: "segment", joint: "joint", part: "part", interface: "interface", load_case: "load case", harness_run: "harness run", work_item: "work item" };
  const KIND_PLURAL = { segment: "Segments", joint: "Joints", part: "Parts", interface: "Interfaces", load_case: "Load cases", harness_run: "Harness runs", work_item: "Work items" };
  const KIND_LIST = ["segment", "joint", "load_case", "part", "interface", "harness_run", "work_item"];
  const FOCUS_CAP = 25, MORPH_MS = 1200, TWEEN_MS = 500, BAR_H = 56;
  const WHATIF_KEY = "freyja.whatif"; // sessionStorage: the what-if the impact page (T12) shows on the graph
  const human = (id) => String(id).replace(/^part\.[^.]+\./, "").replace(/^(seg|jnt|lc|part|work|if|hn|req)\./, "").replace(/^fall-/, "").replace(/[_.-]+/g, " "); // a part drops its region
  const ease = (x) => x * x * (3 - 2 * x);
  const lerp = (a, b, f) => a + (b - a) * f;
  function readWhatif() {
    try { const v = JSON.parse(sessionStorage.getItem(WHATIF_KEY) || "null"); return v && typeof v === "object" && v.status_changes ? v : null; } catch (e) { return null; }
  }
  function segDist(px, py, a, b) { const dx = b[0] - a[0], dy = b[1] - a[1], L2 = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / L2)); return Math.hypot(px - a[0] - t * dx, py - a[1] - t * dy); }

  VIEWS.thread = async (main, r, live) => {
    const t0 = performance.now();
    const [gr, st, sc] = await Promise.all([api("/api/thread/graph"), api("/api/thread/status"), api("/api/thread/scene")]);
    if (!live()) return;
    if (!gr.ok || !gr.body || !gr.body.graph) {
      add(main, section("sec-thread-empty", pageHead("Thread"), banner("The thread graph did not load: " + ((gr.body && gr.body.error) || gr.status))));
      return;
    }
    const graph = gr.body.graph, status = st.ok ? st.body : null, scene = sc.ok ? sc.body : null;
    const types = Object.fromEntries((graph.edge_types || []).map((t) => [t.name, t]));
    const q = new URLSearchParams(location.search);
    const mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
    const G = { view: r.view === "thread" ? "thread" : "orrery", focus: null, edge: r.edge || null, derived: q.get("derived") === "1", whatif: r.whatif ? readWhatif() : null,
      open: null, hover: null, hoverRel: null, s: 0, morph: null, tween: null, userCam: null, raf: 0, frames: 0, times: [], work: [], last: 0, dirty: true,
      reduce: !!(mq && mq.matches), listOpen: pref("threadList") === "1", W: 0, H: 0, F: null, labelCache: {} };
    G.s = G.view === "thread" ? 1 : 0;
    const m = L.threadModel(graph, status, scene, { derived: G.derived });
    G.focus = m.nodes[r.focus] ? r.focus : null;
    const ids = Object.keys(m.nodes).sort();
    const regions = L.regionColours(scene && scene.regions);
    let lit, ts;
    const relight = () => { lit = L.lights(m, G.whatif); ts = L.threadState(m, lit, G.whatif); };
    relight();

    /* -- the page */
    const sky = h("canvas", { class: "gsky", "aria-hidden": "true" });
    const cv = h("canvas", { class: "gscene", tabindex: "0", role: "img",
      "aria-label": "The thread drawn as an orrery of the body's segments or as Ariadne's thread through the pipeline's stations, each record's health shown as light. v switches the view, arrows move along relations, Enter opens, f fits, Esc clears; the Records list beside it holds every record." });
    const tip = h("div", { class: "gtip", role: "tooltip", hidden: true });
    const panel = h("section", { class: "gpanel", "aria-label": "Details", hidden: true });
    const sub = h("span", { class: "gsub" });
    const bO = h("button", { type: "button", onclick: () => setView("orrery") }, "Orrery");
    const bT = h("button", { type: "button", onclick: () => setView("thread") }, "Thread", h("kbd", null, "V"));
    const derivedBox = h("input", { type: "checkbox", id: "gderived", onchange: (ev) => setDerived(ev.target.checked) });
    derivedBox.checked = G.derived;
    const bList = h("button", { type: "button", class: "gbtn", "aria-controls": "glist", onclick: () => setList(!G.listOpen) }, "Records");
    const bar = h("div", { class: "gbar" },
      h("div", { class: "gbrand" }, h("span", { class: "gmark" }, "Thread"), sub),
      h("div", { class: "gctl" }, h("div", { class: "gseg", role: "group", "aria-label": "View" }, bO, bT),
        h("label", { class: "gchk", for: "gderived" }, derivedBox, " derived relations"),
        h("button", { type: "button", class: "gbtn", title: "Fit (f)", onclick: () => fit() }, "Fit", h("kbd", null, "F")), bList));
    const banners_ = h("div", { class: "gbanners" });
    const legend = h("aside", { class: "glegend", "aria-label": "Legend" },
      h("b", null, "Light"),
      ...[["blue", "current"], ["amber", "stale, an input moved"], ["red", "broken"], ["violet", "proposed or unstamped"]].map(([l, w]) => h("span", null, h("i", { class: "dot l-" + l }), w)),
      h("span", null, h("i", { class: "dot l-none" }), "no work touches it"),
      h("b", null, "Form"),
      h("span", null, "medallion: segment"), h("span", null, "ring: joint"), h("span", null, "star: load case"), h("span", null, "gem: part"),
      h("span", null, "diamond: work item"), h("span", null, "armillary: station"),
      h("span", { class: "gw" }, "work: ✓ current  ! stale  ≈ drifted  ? unknown  ∅ unstamped"),
      h("button", { type: "button", class: "lnk gtypes", onclick: () => { G.edge = "types"; syncUrl(); renderPanel(); } }, "What each relation means"));
    const note = h("p", { class: "gnote" });
    legend.append(note);
    const stage = h("div", { class: "gstage" }, sky, cv, bar, banners_, legend, tip, panel);
    const list = h("nav", { class: "glist", id: "glist", "aria-label": "Records", tabindex: "-1" });
    const page = h("div", { class: "sec-thread" + (G.listOpen ? " list-open" : "") }, stage, list);
    add(main, page);
    const scn = window.FreyjaScene ? window.FreyjaScene.create(sky, cv) : null;
    if (!scn) sky.classList.add("nogl");
    else scn.fontsReady.then(() => { G.labelCache = {}; kick(); }); // labels are measured again in the vendored fonts once they load

    function setBanners_() {
      banners_.replaceChildren();
      if (gr.body.behind) add(banners_, h("div", { class: "gbanner" }, gr.body.behind.message.split("`")[0], cmd("python tools/fy thread build")));
      if (G.whatif) {
        add(banners_, h("div", { class: "gbanner whatif", role: "status" }, h("b", null, "what-if, nothing written"),
          " " + (G.whatif.edits || []).join(", ") + " · " + Object.keys(G.whatif.status_changes || {}).length + " work status change" + (Object.keys(G.whatif.status_changes || {}).length === 1 ? "" : "s"),
          h("button", { type: "button", class: "gbtn", onclick: dismissWhatif }, "Dismiss")));
      }
    }
    function dismissWhatif() { G.whatif = null; relight(); setBanners_(); syncUrl(); buildList(); renderPanel(); kick(); }
    function setNote() {
      const authored = L.graphEdges(graph, {}).length;
      note.textContent = ids.length + " records · " + authored + " authored relations" + (G.derived ? ", " + graph.edges.length + " with the derived" : "") +
        ". Hover a record; click to focus its relations; double-click to open it.";
    }

    /* -- layouts and the camera */
    let orr = null, thr = null, thrFrom = null;
    const anchor = {}; // where an interface or a harness run sits in the orrery, which draws it as a line: the middle of its ends
    function relayout() {
      G.W = stage.clientWidth || 1200; G.H = stage.clientHeight || 700;
      orr = L.orreryFit(m, G.W, G.H - BAR_H);
      thr = L.threadLayout(m, G.open);
      thr.camera = L.fitCamera(L.threadBounds(thr), G.W, G.H - BAR_H);
      for (const id of ids) {
        const ends = orr.links[id] || orr.paths[id];
        if (!ends || !ends.length) continue;
        const a = orr.pos[ends[Math.floor((ends.length - 1) / 2)]], b = orr.pos[ends[Math.ceil((ends.length - 1) / 2)]] || a;
        anchor[id] = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, r: 0 };
      }
      if (scn) scn.resize(G.W, G.H);
      G.labelCache = {};
    }
    const fitCam = (v) => (v === "thread" ? thr.camera : orr.camera);
    const morphU = (now) => (G.morph ? Math.max(0, Math.min(1, (now - G.morph.t0) / MORPH_MS)) : 1);
    function sNow(now) {
      if (!G.morph) return G.s;
      const u = morphU(now);
      return G.reduce ? (u < 0.5 ? G.morph.from : G.morph.to) : lerp(G.morph.from, G.morph.to, ease(u));
    }
    const alphaNow = (now) => (G.morph && G.reduce ? Math.abs(1 - 2 * morphU(now)) : 1);
    function camNow(now) {
      if (G.morph) {
        const u = morphU(now), e = G.reduce ? (u < 0.5 ? 0 : 1) : ease(u), a = G.morph.camFrom, b = fitCam(G.view);
        return { x: lerp(a.x, b.x, e), y: lerp(a.y, b.y, e), z: a.z * Math.pow(b.z / a.z, e) };
      }
      return G.userCam || fitCam(G.view);
    }
    function toS(cam) { const cx = G.W / 2, cy = BAR_H + (G.H - BAR_H) / 2; return (x, y) => [(x - cam.x) * cam.z + cx, (y - cam.y) * cam.z + cy]; }
    function fromS(cam, sx, sy) { const cx = G.W / 2, cy = BAR_H + (G.H - BAR_H) / 2; return [(sx - cx) / cam.z + cam.x, (sy - cy) / cam.z + cam.y]; }
    const orrAt = (id) => orr.pos[id] || anchor[id] || { x: 0, y: 0, r: 0 };
    function thrAt(id, now) {
      const b = thr.pos[id];
      if (!G.tween || !thrFrom || !thrFrom.pos[id]) return b;
      const a = thrFrom.pos[id], e = ease(Math.min(1, (now - G.tween.t0) / TWEEN_MS));
      return { x: lerp(a.x, b.x, e), y: lerp(a.y, b.y, e), r: lerp(a.r, b.r, e), stacked: e < 0.5 ? a.stacked : b.stacked };
    }

    /* -- one frame's state, in screen pixels; FreyjaScene draws it, and picking reads it */
    function buildFrame(now) {
      const cam = camNow(now), s = sNow(now), T = toS(cam), k = Math.max(0.55, Math.min(1.6, cam.z));
      const keep = G.focus ? new Set(L.neighbourhood({ edges: m.shown }, G.focus, FOCUS_CAP).nodes) : null;
      const P = {}, nodes = [];
      for (const id of ids) {
        const n = m.nodes[id], a = orrAt(id), b = thrAt(id, now), [x, y] = T(lerp(a.x, b.x, s), lerp(a.y, b.y, s));
        const line = n.kind === "interface" || n.kind === "harness_run";
        const vis = (line ? s : 1) * (b.stacked ? 1 - s : 1);
        const reg = L.REGION_OF[id] && regions[L.REGION_OF[id]] ? regions[L.REGION_OF[id]].colour : "#8b8a94";
        const d = { id, kind: n.kind, status: n.status, x, y, r: lerp(line ? 0 : a.r, b.r, s) * cam.z, light: lit[id].light, glyph: lit[id].glyph, region: reg, vis, stacked: !!b.stacked && s > 0.5 };
        P[id] = d; nodes.push(d);
      }
      const ghostOf = (id) => (orr.ghost[id] ? T(orr.ghost[id].x, orr.ghost[id].y) : null);
      const pts = (arm, ghost) => arm.map((id) => (ghost && ghostOf(id)) || [P[id].x, P[id].y]);
      const centre = T(0, 0);
      const segR = Math.max(1, ...Object.values(orr.pos).map((p) => Math.hypot(p.x, p.y))) * cam.z;
      const orrF = {
        centre, astro: [segR * 0.42, segR * 0.72],
        belt: (() => { const [bx, by] = T(orr.belt.cx, orr.belt.cy); return { cx: bx, cy: by, a: orr.belt.a * cam.z, b: orr.belt.b * cam.z }; })(),
        arms: orr.arms.map((a) => pts(a, false)),
        ghostArms: orr.arms.filter((a) => a.slice(1).every((id) => orr.ghost[id])).map((a) => pts(a, true)),
        ghost: Object.entries(orr.ghost).map(([id, g]) => { const [x, y] = T(g.x, g.y); return { id, x, y, r: g.r * cam.z }; }),
        moonRings: Object.entries(orr.rings).flatMap(([id, rs]) => rs.map((rr) => ({ id, x: P[id].x, y: P[id].y, r: rr * cam.z }))),
        links: Object.entries(orr.links).filter(([, e]) => e.length === 2).map(([id, e]) => ({ id, a: [P[e[0]].x, P[e[0]].y], b: [P[e[1]].x, P[e[1]].y] })),
        paths: Object.entries(orr.paths).filter(([, e]) => e.length >= 2).map(([id, e]) => ({ id, pts: e.map((x) => [P[x].x, P[x].y]) })),
        meteors: Object.entries(orr.trails).map(([id, t], i) => ({ id, tail: T(t.x, t.y), energy: m.recs[id].energy_j || 0, phase: (i * 0.37) % 1 })),
      };
      const TT = T;
      const spiralPts = (t0, t1) => { const out = []; for (let t = t0; t <= t1 + 1e-6; t += 0.035) { const p = L.spiralAt(Math.min(t, t1)); out.push(TT(p.x, p.y)); } return out; };
      const thrF = {
        stations: thr.stations.map((S_, i) => { const [x, y] = TT(S_.x, S_.y), st_ = ts.stations[i]; return { i, name: S_.name, x, y, r: S_.r * cam.z, light: st_.light, nonEmpty: st_.nonEmpty,
          collapsed: S_.collapsed, count: S_.count, stack: S_.stack && G.open !== i ? TT(S_.stack.x, S_.stack.y) : null }; }),
        stretches: ts.stretches,
        spiral: (i0, i1) => spiralPts(L.stationT(i0), L.stationT(i1)),
        lead: spiralPts(0.15, L.stationT(0)),
        spokes: ids.filter((id) => thr.station[id] !== undefined && !thr.pos[id].stacked).map((id) => { const S_ = thr.stations[thr.station[id]]; return { id, a: TT(S_.x, S_.y), b: [P[id].x, P[id].y] }; }),
      };
      const rel = [];
      if (G.focus) for (const e of m.shown) {
        if (e.from !== G.focus && e.to !== G.focus) continue;
        if (keep && !(keep.has(e.from) && keep.has(e.to))) continue;
        const a = P[e.from], b = P[e.to], key = e.type + "|" + e.from + "|" + e.to;
        if (!a || !b) continue;
        rel.push({ key, type: e.type, from: e.from, to: e.to, a: [a.x, a.y], b: [b.x, b.y], hot: key === G.edge || key === G.hoverRel });
      }
      const consumes = m.edges.filter((e) => e.type === "consumes" && P[e.to] && P[e.from]).map((e, i) => ({ from: e.to, to: e.from, phase: (i * 0.29) % 1 }));
      const pulses = [];
      if (G.whatif) {
        for (const ed of G.whatif.edits || []) {
          const a = String(ed).split("=")[0], rec = L.recordOfAddress(a);
          if (rec && P[rec]) { pulses.push({ x: P[rec].x, y: P[rec].y, r: P[rec].r }); continue; }
          const si = L.stationOfSource(L.sourceOf(a));
          if (si !== null && s > 0.5) pulses.push({ x: thrF.stations[si].x, y: thrF.stations[si].y, r: thrF.stations[si].r });
          if (s <= 0.5) for (const w of Object.keys(G.whatif.status_changes || {})) if (P[w]) pulses.push({ x: P[w].x, y: P[w].y, r: P[w].r });
        }
      }
      const F = { W: G.W, H: G.H, t: now / 1000, reduce: G.reduce, s, alpha: alphaNow(now), cam, k, P, nodes, keep, focus: G.focus, hover: G.hover, orr: orrF, thr: thrF,
        rel, consumes, pulses, view: G.view, labelSets: [] };
      F.labelSets = labelSets(F, now);
      return F;
    }

    /* -- labels: requested here, placed by FreyjaLogic.placeLabels against every disc; a label with no room is hidden and shown on hover */
    function labelReqs(view, cam) {
      const T = toS(cam), k = Math.max(0.55, Math.min(1.6, cam.z)), f = scn.fonts, C = scn.colours, reqs = [], discs = [];
      const box = (key, id, lines, x, y, r, cands, pri, anchorFn) => { const b = scn.labelBox(lines); reqs.push(Object.assign(b, { key, id, x, y, r, cands, pri, anchor: anchorFn })); };
      const lf = [f.lf(k), f.size.lf(k)], sf = [f.sf(k), f.size.sf(k)];
      const all8 = ["below", "above", "right", "left", "below-right", "above-right", "below-left", "above-left"];
      if (view === "orrery") {
        for (const id of ids) {
          const p = orr.pos[id];
          if (!p) continue;
          const [x, y] = T(p.x, p.y), r = p.r * cam.z, kind = m.nodes[id].kind, at = () => (G.F && G.F.P[id] ? [G.F.P[id].x, G.F.P[id].y] : [x, y]);
          discs.push({ x, y, r });
          if (kind === "segment") box("o:" + id, id, [[human(id), lf[0], C.INK, lf[1]]], x, y, r, all8, 50, at);
          else if ((kind === "part" || kind === "work_item") && orr.placedBy[id] === "moon") box("o:" + id, id, [[human(id), sf[0], C.MUTE, sf[1]]], x, y, r, ["right", "left", "below-right", "above-right", "below-left", "above-left", "below", "above"], 20, at);
          else if (orr.placedBy[id] && orr.placedBy[id].startsWith("belt")) box("o:" + id, id, [[human(id), sf[0], C.MUTE, sf[1]]], x, y, r, ["right", "left", "below", "above"], 25, at);
        }
        for (const [id, t] of Object.entries(orr.trails)) {
          const [x, y] = T(t.x, t.y), e = m.recs[id].energy_j;
          box("t:" + id, id, [[human(id) + (e ? ", " + e + " J" : ""), sf[0], C.MUTE, sf[1]]], x, y, 0, ["at", "below", "above", "right", "left"], 30, () => { const g = G.F && G.F.orr.meteors.find((mm) => mm.id === id); return g ? g.tail : [x, y]; });
        }
      } else {
        for (const id of ids) { const p = thr.pos[id]; if (p && !p.stacked) { const [x, y] = T(p.x, p.y); discs.push({ x, y, r: p.r * cam.z }); } }
        thr.stations.forEach((S_, i) => {
          const [x, y] = T(S_.x, S_.y), st_ = ts.stations[i];
          discs.push({ x, y, r: S_.r * cam.z });
          if (S_.stack && G.open !== i) { const [sx, sy] = T(S_.stack.x, S_.stack.y); discs.push({ x: sx, y: sy, r: 11 * Math.max(0.8, k) }); }
          const ring = Math.max(S_.r, ...S_.beads.filter((id) => thr.pos[id]).map((id) => Math.hypot(thr.pos[id].x - S_.x, thr.pos[id].y - S_.y) + thr.pos[id].r)) * cam.z;
          const out = Math.atan2(S_.y, S_.x), cx = Math.cos(out), cy = Math.sin(out);
          const pref_ = cx > 0.35 ? ["right", "above-right", "below-right"] : cx < -0.35 ? ["left", "above-left", "below-left"] : cy < 0 ? ["above", "above-right", "above-left"] : ["below", "below-right", "below-left"];
          box("s:" + i, null, [[S_.name, lf[0], st_.nonEmpty ? C.HOT : C.MUTE, lf[1]], [stationSub(i), sf[0], C.MUTE, sf[1]]], x, y, ring, pref_.concat(all8.filter((c) => !pref_.includes(c))), 60, () => [x, y]);
        });
      }
      return { reqs, discs };
    }
    function stationSub(i) {
      const st_ = ts.stations[i];
      if (i === 0) return st_.nonEmpty ? "params/snapshot.meta.json" : "no snapshot metadata";
      if (!st_.nonEmpty) return "none yet";
      const by = {};
      for (const id of st_.records) by[m.nodes[id].kind] = (by[m.nodes[id].kind] || 0) + 1;
      const parts = KIND_LIST.filter((kk) => by[kk]).map((kk) => by[kk] + " " + (by[kk] === 1 ? KIND_WORD[kk] : KIND_PLURAL[kk].toLowerCase()));
      if (!parts.length) { const n = st_.sources.reduce((a, s_) => a + (m.sources[s_] || 0), 0); return n + " address" + (n === 1 ? "" : "es") + " consumed, " + st_.sources.length + " source" + (st_.sources.length === 1 ? "" : "s"); }
      return parts.join(", ");
    }
    function avoidRects() {
      const rect = (el) => { if (!el || el.hidden || !el.offsetParent) return null; const a = el.getBoundingClientRect(), b = stage.getBoundingClientRect(); return { x0: a.left - b.left, y0: a.top - b.top, x1: a.right - b.left, y1: a.bottom - b.top }; };
      return [rect(legend), rect(panel), rect(banners_)].filter((x) => x && x.x1 > x.x0);
    }
    function placeFor(view, cam) {
      const key = [view, cam.x.toFixed(2), cam.y.toFixed(2), cam.z.toFixed(4), G.W, G.H, G.open, panel.hidden ? 0 : 1, G.whatif ? 1 : 0].join("|");
      if (G.labelCache[view] && G.labelCache[view].key === key) return G.labelCache[view].res;
      const { reqs, discs } = labelReqs(view, cam);
      const res = L.placeLabels(reqs, discs, { x0: 4, y0: BAR_H + 2, x1: G.W - 4, y1: G.H - 4 }, avoidRects());
      const byKey = Object.fromEntries(reqs.map((q_) => [q_.key, q_]));
      res.items = res.placed.map((p) => { const q_ = byKey[p.key], a = q_.anchor(); return Object.assign({}, p, { id: q_.id, lines: q_.lines, alignF: 0.5, ax: a[0], ay: a[1], anchor: q_.anchor }); });
      res.discs = discs;
      G.labelCache[view] = { key, res };
      return res;
    }
    function labelSets(F, now) {
      if (!scn) return [];
      const sets = [];
      const views = G.morph ? ["orrery", "thread"] : [G.view];
      for (const v of views) {
        const res = placeFor(v, !G.morph && G.userCam ? G.userCam : fitCam(v));
        const alpha = v === "thread" ? F.s : 1 - F.s;
        const placed = res.items.map((it) => { if (!G.morph) return it; const a = it.anchor(); return Object.assign({}, it, { x: it.x + a[0] - it.ax, y: it.y + a[1] - it.ay }); });
        sets.push({ view: v, alpha, placed, hidden: res.hidden });
      }
      // the focused record's name and the relation names, placed against what is drawn
      if (G.focus && F.P[G.focus]) {
        const f = scn.fonts, C = scn.colours, k = F.k, p = F.P[G.focus];
        const taken = sets.flatMap((s_) => (s_.alpha > 0.5 ? s_.placed : [])).map((b) => ({ x0: b.x, y0: b.y, x1: b.x + b.w, y1: b.y + b.h }));
        const reqs = [];
        const own = sets.some((s_) => s_.alpha > 0.5 && s_.placed.some((b) => b.id === G.focus));
        const lb = scn.labelBox([[human(G.focus), f.lf(k), C.HOT, f.size.lf(k)]]);
        if (!own) reqs.push(Object.assign(lb, { key: "f:" + G.focus, id: null, x: p.x, y: p.y, r: p.r + 4, cands: ["above", "below", "right", "left", "above-right", "above-left"], pri: 100 }));
        for (const rr of F.rel) { // the relation's name somewhere along its line, or just beside it
          const b = scn.labelBox([[rr.type.replace(/_/g, " "), "italic 500 " + Math.round(13 + k) + "px \"Cormorant Garamond\", Georgia, serif", C.HOT, Math.round(13 + k)]]);
          const dx = rr.b[0] - rr.a[0], dy = rr.b[1] - rr.a[1], Ln = Math.hypot(dx, dy) || 1, nx = -dy / Ln, ny = dx / Ln, cands = [];
          for (const t of [0.5, 0.35, 0.65, 0.25, 0.75]) for (const o of [0, 1, -1]) cands.push([rr.a[0] + dx * t + nx * o * (b.h * 0.9), rr.a[1] + dy * t + ny * o * (b.h * 0.9)]);
          reqs.push(Object.assign(b, { key: "r:" + rr.key, id: null, x: (rr.a[0] + rr.b[0]) / 2, y: (rr.a[1] + rr.b[1]) / 2, r: 0, cands, pri: 90 }));
        }
        const discs = F.nodes.filter((n) => n.vis > 0.3 && !n.stacked).map((n) => ({ x: n.x, y: n.y, r: n.r }));
        const res = L.placeLabels(reqs, discs, { x0: 4, y0: BAR_H + 2, x1: G.W - 4, y1: G.H - 4 }, avoidRects().concat(taken));
        const byKey = Object.fromEntries(reqs.map((q_) => [q_.key, q_]));
        sets.push({ view: "focus", alpha: 1, placed: res.placed.map((pl) => Object.assign({}, pl, { id: null, lines: byKey[pl.key].lines, alignF: 0.5 })), hidden: res.hidden });
      }
      return sets;
    }

    /* -- the frame loop: it stops while the tab is hidden, and with reduced motion it draws only when something changed */
    function tick(now) {
      G.raf = 0;
      if (!document.body.contains(cv)) { detach(); return; }
      if (G.morph && now - G.morph.t0 >= MORPH_MS) { G.s = G.morph.to; G.morph = null; G.labelCache = {}; }
      if (G.tween && now - G.tween.t0 >= TWEEN_MS) { G.tween = null; thrFrom = null; }
      const w0 = performance.now();
      const F = buildFrame(now);
      G.F = F;
      if (scn) scn.draw(F);
      G.work.push(performance.now() - w0); if (G.work.length > 900) G.work.shift(); // the frame's own work: building it and issuing its drawing
      if (G.last) { G.times.push(now - G.last); if (G.times.length > 900) G.times.shift(); } // the interval between frames, which the display's rate bounds
      G.last = now;
      G.frames++;
      G.dirty = false;
      schedule();
    }
    function schedule() {
      if (G.raf || document.hidden || !document.body.contains(cv)) return;
      if (G.reduce && !G.morph && !G.tween && !G.dirty) { G.last = 0; return; }
      G.raf = requestAnimationFrame(tick);
    }
    function kick() { G.dirty = true; schedule(); }
    const onVis = () => { if (document.hidden) { if (G.raf) cancelAnimationFrame(G.raf); G.raf = 0; G.last = 0; } else kick(); };
    document.addEventListener("visibilitychange", onVis);
    const ro = window.ResizeObserver ? new ResizeObserver(() => { relayout(); kick(); }) : null;
    if (ro) ro.observe(stage);
    function detach() { document.removeEventListener("visibilitychange", onVis); document.removeEventListener("keydown", onKeyG); if (ro) ro.disconnect(); if (G.raf) cancelAnimationFrame(G.raf); G.raf = 0; }

    /* -- state changes */
    function syncUrl() {
      const want = L.routeFormat({ name: "thread", view: G.view, focus: G.focus || undefined, edge: G.edge || undefined, whatif: G.whatif ? "1" : undefined });
      if (location.hash !== want) history.replaceState(null, "", want);
    }
    function setView(v, instant) { // instant: no morph (a test that is not about the morph)
      if (v === G.view && !G.morph) return;
      const now = performance.now();
      G.morph = instant ? null : { t0: now, from: sNow(now), to: v === "thread" ? 1 : 0, camFrom: camNow(now) };
      if (instant) G.s = v === "thread" ? 1 : 0;
      G.view = v; G.userCam = null; G.labelCache = {};
      syncUrl(); syncBar(); kick();
    }
    function syncBar() {
      bO.setAttribute("aria-pressed", String(G.view === "orrery")); bT.setAttribute("aria-pressed", String(G.view === "thread"));
      sub.textContent = G.view === "thread" ? "Ariadne's thread, through the pipeline" : "an orrery of the body";
      bList.setAttribute("aria-expanded", String(G.listOpen));
    }
    function setFocus(id, from) {
      G.focus = id && m.nodes[id] ? id : null; G.edge = null;
      syncUrl(); markList(from !== "list"); renderPanel(); kick();
    }
    function setEdge(key) { G.edge = key; syncUrl(); renderPanel(); kick(); }
    function setDerived(on) { G.derived = on; m.shown = L.graphEdges(graph, { derived: on }); setNote(); renderPanel(); kick(); }
    function setList(open) { G.listOpen = open; pref("threadList", open ? "1" : "0"); page.classList.toggle("list-open", open); syncBar(); }
    function setOpen(i) { // fan a collapsed station out, or fold it back
      thrFrom = thr; G.open = G.open === i ? null : i;
      thr = L.threadLayout(m, G.open); thr.camera = thrFrom.camera;
      G.tween = { t0: performance.now() }; G.labelCache = {}; kick();
    }
    function fit() { G.userCam = null; G.labelCache = {}; kick(); }
    function zoomAt(f, sx, sy) {
      const cam = camNow(performance.now()), [wx, wy] = fromS(cam, sx, sy), z = Math.min(12, Math.max(0.05, cam.z * f));
      const cx = G.W / 2, cy = BAR_H + (G.H - BAR_H) / 2;
      G.userCam = { x: wx - (sx - cx) / z, y: wy - (sy - cy) / z, z };
      kick();
    }

    /* -- the list: every record, links to its page, focus kept in step with the canvas */
    function buildList() {
      list.replaceChildren();
      add(list, h("h2", { class: "sec" }, "Records ", h("span", { class: "muted" }, String(ids.length))));
      for (const kind of KIND_LIST.concat(Object.values(m.nodes).map((n) => n.kind).filter((kk) => !KIND_LIST.includes(kk)))) {
        const of = ids.filter((id) => m.nodes[id].kind === kind);
        if (!of.length || list.querySelector('[data-kind="' + kind + '"]')) continue;
        add(list, h("h3", { "data-kind": kind }, (KIND_PLURAL[kind] || kind) + " ", h("span", { class: "muted" }, String(of.length))),
          h("ul", null, of.map((id) => h("li", null, h("a", { href: L.routeFormat({ name: "record", id }), "data-id": id },
            h("i", { class: "dot l-" + (lit[id].light || "none"), "aria-hidden": "true" }), h("span", { class: "nm" }, human(id)), h("span", { class: "mono id" }, id),
            h("span", { class: "sr" }, ", light " + L.LIGHT_WORD[lit[id].light] + (lit[id].glyph ? ", work " + m.work[id] : "")))))));
      }
      markList(false);
    }
    function markList(scroll) {
      for (const a of list.querySelectorAll("a[data-id]")) {
        const on = a.getAttribute("data-id") === G.focus;
        if (on) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
        if (on && scroll && G.listOpen && a.scrollIntoView) a.scrollIntoView({ block: "nearest" });
      }
    }
    list.addEventListener("focusin", (ev) => {
      const a = ev.target.closest && ev.target.closest("a[data-id]");
      if (!G.listOpen) setList(true);
      if (a && a.getAttribute("data-id") !== G.focus) setFocus(a.getAttribute("data-id"), "list");
    });
    list.addEventListener("keydown", (ev) => {
      const links = [...list.querySelectorAll("a[data-id]")], i = links.indexOf(document.activeElement);
      const to = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: links.length - 1 }[ev.key];
      if (to === undefined || i < 0) return;
      ev.preventDefault(); ev.stopPropagation();
      const t = links[Math.max(0, Math.min(links.length - 1, to))];
      if (t) t.focus();
    });

    /* -- the panel: a focused record, an edge, or every relation type */
    async function renderPanel() {
      panel.replaceChildren();
      panel.hidden = !(G.focus || G.edge);
      legend.hidden = !panel.hidden; // the panel takes the legend's corner while it is open
      G.labelCache = {};
      if (G.edge === "types") return typesPanel();
      if (G.edge) return edgePanel(G.edge);
      if (G.focus) return focusPanel(G.focus);
    }
    const closeBtn = () => h("button", { type: "button", class: "gclose", "aria-label": "Close", onclick: () => { if (G.edge) { G.edge = null; syncUrl(); renderPanel(); } else setFocus(null); } }, "×");
    function lightLine(id) {
      const l = lit[id];
      return h("p", { class: "glight" }, h("i", { class: "dot l-" + (l.light || "none") }), " ", h("b", null, "Light: " + L.LIGHT_WORD[l.light] + (l.glyph ? " " + l.glyph : "")), ". " + l.reason + ".");
    }
    async function focusPanel(id) {
      const n = m.nodes[id], hood = L.neighbourhood({ edges: m.shown }, id, FOCUS_CAP);
      const box_ = h("div", { class: "gp" });
      add(panel, closeBtn(), box_);
      const rels = m.shown.filter((e) => e.from === id || e.to === id).sort((a, b) => (a.type < b.type ? -1 : a.type > b.type ? 1 : 0));
      add(box_, h("div", { class: "small muted" }, KIND_WORD[n.kind] || n.kind), h("h2", null, human(id)), h("div", { class: "fid" }, idRef(id)),
        h("div", null, statusPill(n.status), m.work[id] ? [" work ", statusPill(m.work[id])] : null), lightLine(id),
        h("p", { class: "pk-title small" }, (m.recs[id] && m.recs[id].purpose) || ""),
        h("div", { class: "acts" }, h("a", { href: L.routeFormat({ name: "record", id }) }, "Open the record page"),
          n.kind === "work_item" ? h("a", { href: L.routeFormat({ name: "why", id }) }, "Its stale trace") : null),
        h("h3", null, "Relations ", h("span", { class: "muted" }, String(rels.length) + (G.derived ? "" : " authored"))),
        rels.length ? h("ul", { class: "lines small" }, rels.map((e) => {
          const other = e.from === id ? e.to : e.from, key = e.type + "|" + e.from + "|" + e.to;
          return h("li", null, h("button", { type: "button", class: "lnk mono", title: (types[e.type] || {}).doc || "", onclick: () => setEdge(key) }, e.type), e.from === id ? " → " : " ← ",
            h("button", { type: "button", class: "lnk", onclick: () => setFocus(other) }, human(other)));
        })) : h("p", { class: "small muted" }, "None" + (G.derived ? "." : " authored; the derived relations toggle shows the inverses.")),
        hood.more.length ? h("p", { class: "small muted" }, "The graph lights " + (hood.nodes.length - 1) + " neighbours (the dossier's cap of " + FOCUS_CAP + " records); " + hood.more.length + " more are listed above.") : null);
      if (n.kind === "work_item") {
        const res = await api("/api/thread/record/" + encodeURIComponent(id));
        if (!live() || G.focus !== id) return;
        const c = L.lensCounts((res.body && res.body.derived && res.body.derived.consumes) || []);
        const rec = Object.entries(c.records).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)), files = Object.entries(c.files).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
        const total = rec.concat(files).reduce((s_, x) => s_ + x[1], 0);
        if (total) add(box_, h("h3", null, "Consumes ", h("span", { class: "muted" }, total + " addresses")),
          h("table", { class: "grid small" }, rec.map(([i, k_]) => h("tr", null, h("td", null, h("button", { type: "button", class: "lnk", onclick: () => setFocus(i) }, human(i))), h("td", { class: "nowrap" }, String(k_)))),
            files.map(([f_, k_]) => h("tr", null, h("td", null, f_ === "snapshot" ? h("span", { class: "mono" }, "snapshot") : S.known.paths.has(f_) ? pathRef(f_) : h("span", { class: "mono" }, f_)), h("td", { class: "nowrap" }, String(k_))))));
      }
      const p = await peekData(id);
      if (!p || !live() || G.focus !== id) return;
      if (p.facts && p.facts.length) box_.insertBefore(h("dl", { class: "kv small" }, p.facts.map(([k_, v]) => [h("dt", null, k_), h("dd", null, linkText(String(v)))])), box_.querySelector(".acts"));
    }
    function typesPanel() {
      add(panel, closeBtn(), h("div", { class: "gp" }, h("h2", null, "Relations"), h("p", { class: "small muted" }, "Every relation type in thread/graph.json's registry; each opens its documentation."),
        h("ul", { class: "lines small gtypelist" }, (graph.edge_types || []).map((t) => h("li", null, h("button", { type: "button", class: "lnk mono", "data-type": t.name, onclick: () => setEdge(t.name) }, t.name),
          h("span", { class: "muted" }, " " + graph.edges.filter((e) => e.type === t.name).length + (t.origin === "derived" ? " · derived" : "")))))));
    }
    async function edgePanel(key) {
      const [type, from, to] = key.split("|");
      const t = types[type];
      const box_ = h("div", { class: "gp edgepanel" });
      add(panel, closeBtn(), box_);
      if (!t) { add(box_, banner("No relation type " + type + " in thread/graph.json")); return; }
      add(box_, h("div", { class: "small muted" }, "relation type · " + t.origin), h("h2", { class: "mono" }, t.name), h("p", { class: "doc" }, linkText(t.doc)),
        h("dl", { class: "kv small" }, h("dt", null, "from"), h("dd", null, t.from_kinds.map((k_) => KIND_WORD[k_] || k_).join(", ")), h("dt", null, "to"), h("dd", null, t.to_kinds.map((k_) => KIND_WORD[k_] || k_).join(", "))));
      if (!from) return;
      add(box_, h("h3", null, "This relation"), h("p", null, idRef(from), " → ", idRef(to)));
      const inst = h("div", { class: "small" });
      add(box_, inst);
      if (type === "housed_in" && status && status.budgets) {
        const b = status.budgets.segments[to], c = b && b.claims.find((x) => x.part === from);
        if (c) add(inst, h("p", null, "Claim: ", h("span", { class: "mono" }, c.arithmetic + " = " + c.total_kg + " kg")),
          h("p", { class: "muted" }, to + ": target " + (b.target_kg === null ? "none" : b.target_kg + " kg") + ", claimed " + b.claimed_kg + " kg" + (b.over ? " (OVER)" : "")));
      } else if (type === "consumes") {
        const res = await api("/api/thread/record/" + encodeURIComponent(from));
        if (!live() || G.edge !== key) return;
        const addrs = ((res.body && res.body.derived && res.body.derived.consumes) || []).filter((a) => L.recordOfAddress(a) === to);
        const rows = await Promise.all(addrs.map((a) => api("/api/ui/address?a=" + encodeURIComponent(a)).then((x) => [a, x.body || {}])));
        if (!live() || G.edge !== key) return;
        add(inst, h("p", null, addrs.length + " consumed address" + (addrs.length === 1 ? "" : "es") + " into " + to + ":"),
          h("table", { class: "grid" }, h("tr", null, h("th", null, "address"), h("th", null, "hash now")),
            rows.map(([a, d]) => h("tr", null, h("td", null, refEl({ t: "addr", s: a, address: a })), h("td", { class: "mono" }, d.resolves ? d.hash : "does not resolve")))));
      } else if ((type === "zone_in" || type === "contact_in") && m.nodes[from] && m.nodes[from].kind === "load_case") {
        const res = await api("/api/thread/record/" + encodeURIComponent(from));
        if (!live() || G.edge !== key) return;
        const d = (res.body && res.body.derived) || {}, ev = d.evidence || [];
        add(inst, h("p", null, "Sourcing: ", h("b", null, d.sourcing || "?")),
          ev.length ? h("table", { class: "grid" }, h("tr", null, h("th", null, "evidence"), h("th", null, "admissible"), h("th", null, "why")),
            ev.map((e) => h("tr", null, h("td", null, e.kind === "decision" ? [idRef(e.record), " ", h("a", { class: "mono clause", href: L.routeFormat({ name: "decision", id: e.record, h: String(e.clause || "").split("(")[0] }) }, e.clause)] : e.kind === "literature" ? [pathRef(e.file), " row " + e.row] : pathRef(e.path)),
              h("td", null, e.admissible ? "yes" : "no"), h("td", { class: "muted" }, linkText(e.reason || "")))))
            : h("p", { class: "muted" }, "No evidence entries on this load case."));
      }
    }

    /* -- picking, the hover card, pointer and keys */
    function pick(x, y) {
      const F = G.F;
      if (!F) return null;
      for (const r_ of F.rel) if (segDist(x, y, r_.a, r_.b) <= 5 && Math.hypot(x - r_.a[0], y - r_.a[1]) > 8 && Math.hypot(x - r_.b[0], y - r_.b[1]) > 8) return { rel: r_.key };
      let best = null, bd = 1e9;
      for (const n of F.nodes) {
        if (n.vis < 0.3 || n.stacked) continue;
        const d = Math.hypot(n.x - x, n.y - y);
        if (d < Math.max(n.r + 6, 11) && d < bd) { bd = d; best = { id: n.id }; }
      }
      if (best) return best;
      if (F.s > 0.5) for (const st_ of F.thr.stations) {
        if (st_.stack && Math.hypot(st_.stack[0] - x, st_.stack[1] - y) < 14) return { station: st_.i, stack: true };
        if (Math.hypot(st_.x - x, st_.y - y) < st_.r + 6) return { station: st_.i };
      }
      if (F.s < 0.5) {
        for (const l of F.orr.links) if (segDist(x, y, l.a, l.b) <= 5) return { id: l.id };
        for (const p of F.orr.paths) for (let i = 1; i < p.pts.length; i++) if (segDist(x, y, p.pts[i - 1], p.pts[i]) <= 5) return { id: p.id };
      }
      return null;
    }
    function showTip(hit, x, y) {
      if (!hit) { tip.hidden = true; return; }
      tip.replaceChildren();
      if (hit.rel) {
        const t = types[hit.rel.split("|")[0]] || {};
        add(tip, h("strong", { class: "mono" }, t.name || hit.rel), h("span", { class: "h" }, t.doc || ""));
      } else if (hit.station !== undefined) {
        const st_ = ts.stations[hit.station], S_ = thr.stations[hit.station];
        add(tip, h("strong", null, st_.name), h("span", { class: "id" }, "station " + (hit.station + 1) + " of 9"),
          h("span", { class: "h" }, stationSub(hit.station) + (st_.nonEmpty ? "" : ": unlit")),
          h("span", { class: "h" }, "Light: " + L.LIGHT_WORD[st_.light] + (st_.light ? ", from " + st_.reason : "")),
          S_.collapsed ? h("span", { class: "h" }, G.open === hit.station ? "Click to fold its " + S_.count + " records back." : "Click to fan out its " + S_.count + " records.") : null);
      } else {
        const id = hit.id, n = m.nodes[id], l = lit[id], rec = m.recs[id] || {};
        add(tip, h("strong", null, human(id)), h("span", { class: "id" }, id),
          h("span", { class: "h" }, (KIND_WORD[n.kind] || n.kind) + ", " + n.status + (m.work[id] ? ", work " + ((G.whatif && G.whatif.status_changes[id] && G.whatif.status_changes[id].to) || m.work[id]) : "")),
          h("span", { class: "h" }, "Light: " + L.LIGHT_WORD[l.light] + (l.glyph ? " " + l.glyph : "") + ". " + l.reason),
          rec.energy_j ? h("span", { class: "h" }, rec.energy_j + " J design energy" + (m.rel[id] && m.rel[id].contact_in ? ", strikes " + m.rel[id].contact_in : "")) : null,
          rec.purpose ? h("span", { class: "h muted" }, rec.purpose.length > 180 ? rec.purpose.slice(0, 179) + "…" : rec.purpose) : null);
      }
      tip.hidden = false;
      const bw = tip.offsetWidth, bh = tip.offsetHeight;
      tip.style.left = Math.min(G.W - bw - 10, x + 16) + "px";
      tip.style.top = Math.min(G.H - bh - 10, y + 16) + "px";
    }
    let drag = null;
    const local = (ev) => { const b = cv.getBoundingClientRect(); return [ev.clientX - b.left, ev.clientY - b.top]; };
    cv.addEventListener("pointerdown", (ev) => { if (ev.button !== 0) return; drag = { x: ev.clientX, y: ev.clientY, cam: camNow(performance.now()), moved: false, id: ev.pointerId }; });
    cv.addEventListener("pointermove", (ev) => {
      const [x, y] = local(ev);
      if (drag && ev.pointerId === drag.id) {
        const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
        if (!drag.moved && Math.abs(dx) + Math.abs(dy) > 3) { drag.moved = true; try { cv.setPointerCapture(ev.pointerId); } catch (e) { /* released */ } }
        if (drag.moved) { G.userCam = { x: drag.cam.x - dx / drag.cam.z, y: drag.cam.y - dy / drag.cam.z, z: drag.cam.z }; tip.hidden = true; kick(); return; }
      }
      const hit = pick(x, y);
      const hov = hit && hit.id ? hit.id : null, hrel = hit && hit.rel ? hit.rel : null;
      if (hov !== G.hover || hrel !== G.hoverRel) { G.hover = hov; G.hoverRel = hrel; kick(); }
      cv.style.cursor = hit ? "pointer" : drag ? "grabbing" : "default";
      showTip(hit, x, y);
    });
    const endDrag = () => { setTimeout(() => { drag = null; }, 0); };
    cv.addEventListener("pointerup", endDrag);
    cv.addEventListener("pointercancel", endDrag);
    cv.addEventListener("pointerleave", () => { tip.hidden = true; if (G.hover || G.hoverRel) { G.hover = null; G.hoverRel = null; kick(); } });
    cv.addEventListener("wheel", (ev) => { ev.preventDefault(); const [x, y] = local(ev); zoomAt(Math.exp(-ev.deltaY * 0.0015), x, y); }, { passive: false });
    cv.addEventListener("click", (ev) => {
      if (drag && drag.moved) return;
      const [x, y] = local(ev), hit = pick(x, y);
      if (hit && hit.rel) setEdge(hit.rel);
      else if (hit && hit.station !== undefined) { if (thr.stations[hit.station].collapsed) setOpen(hit.station); }
      else if (hit && hit.id) setFocus(hit.id === G.focus ? null : hit.id);
      else if (G.focus || G.edge) { G.edge = null; setFocus(null); }
    });
    cv.addEventListener("dblclick", (ev) => { const [x, y] = local(ev), hit = pick(x, y); if (hit && hit.id) location.hash = L.routeFormat({ name: "record", id: hit.id }); });
    const onKeyG = (ev) => {
      if (!document.body.contains(cv)) { detach(); return; }
      if (ev.ctrlKey || ev.metaKey || ev.altKey || typing(ev.target) || Date.now() - S.gAt < 1500 || !$("keys").hidden) return;
      if (list.contains(ev.target) && ev.key !== "Escape" && ev.key !== "v" && ev.key !== "f") return;
      if (ev.key === "v") { setView(G.view === "orrery" ? "thread" : "orrery"); return; }
      if (ev.key === "f") { fit(); return; }
      if (ev.key === "Escape") {
        if (G.edge) { G.edge = null; syncUrl(); renderPanel(); kick(); } else if (G.focus) setFocus(null); else if (G.open !== null) setOpen(G.open);
        return;
      }
      if (ev.key === "Enter" && G.focus && (ev.target === cv || ev.target === document.body)) { location.hash = L.routeFormat({ name: "record", id: G.focus }); return; }
      const dir = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
      if (!dir || !G.F) return;
      ev.preventDefault();
      if (!G.focus) { setFocus(ids[0]); return; }
      const a = G.F.P[G.focus], best = L.neighbourhood({ edges: m.shown }, G.focus, FOCUS_CAP).nodes.slice(1).map((id) => {
        const b = G.F.P[id], dx = b.x - a.x, dy = b.y - a.y, along = dx * dir[0] + dy * dir[1], across = Math.abs(dx * dir[1]) + Math.abs(dy * dir[0]);
        return { id, along, score: along + 2 * across };
      }).filter((c) => c.along > 0).sort((p, q_) => p.score - q_.score || (p.id < q_.id ? -1 : 1))[0];
      if (best) setFocus(best.id);
    };
    document.addEventListener("keydown", onKeyG);

    relayout();
    syncBar(); setBanners_(); setNote(); buildList(); renderPanel(); syncUrl();
    G.F = buildFrame(performance.now());
    kick();
    cv.dataset.paintMs = String(Math.round(performance.now() - t0));
    S.graph = { state: () => G, model: () => m, lights: () => lit, threadState: () => ts, orrery: () => orr, thread: () => thr, frame: () => G.F, setView, setFocus, setEdge,
      setOpen, fit, zoomAt, pick, kick, labels: () => (scn ? scn.out.labels : null), labelDiscs: () => Object.fromEntries(Object.entries(G.labelCache).map(([v, c]) => [v, c.res.discs])), scene: scn,
      stats: () => ({ frames: G.frames, times: G.times.slice(), work: G.work.slice() }), relayout };
    window.FreyjaGraph = S.graph; // for the tests and the memo's measurements
  };
  /* ---------------------------------------------------------------- the body page (T18, Amendment 4): static/body.js, handed this page's kit */
  VIEWS.body = (main, r, live) => window.FreyjaBodyPage.render(main, r, live, {
    h, add, api, section, banner, pathRef, idRef, linkText, pref, human, cmd, KIND_WORD,
    peekSoon: (el) => { clearTimeout(peekTimer); peekTimer = setTimeout(() => showPeek(el), PEEK_MS); }, peekHide: hidePeek });
  /* ---------------------------------------------------------------- the Tools menu's pages (record 0040, proposed): static/tools.js, handed this page's kit */
  VIEWS.tools = (main, r, live) => window.FreyjaTools.render(main, r, live, { h, add, api, section, banner, pathRef, idRef, act: startAction });  // act: the Tests page's Run (T11)
  /* ---------------------------------------------------------------- the Agents tab (agent team brief 2, T8): static/agents.js, handed this page's kit */
  VIEWS.agents = (main, r, live) => window.FreyjaAgents.render(main, r, live, { h, add, api, section, banner, pageHead, mdEl, L });
  /* ---------------------------------------------------------------- the Harmonia tab (body plans brief 1): static/harmonia.js, handed this page's kit */
  VIEWS.harmonia = (main, r, live) => window.FreyjaHarmonia.render(main, r, live, { h, add, api, section, banner, pageHead, L, pref });
  /* ---------------------------------------------------------------- the library (T14, T15)
   * Decisions, memos and briefs, parsed on the server only by the conventions the brief names (tools/ui/library.py); a file that follows none
   * of them is shown whole. Every id in them is a link. */
  const LIB_TABS = [["decisions", "Decisions"], ["memos", "Memos"], ["briefs", "Briefs"], ["schemas", "Schemas"], ["checks", "Checks"], ["catalog", "Catalog"], ["requirements", "Requirements"]];
  function libNav(cur) {
    return h("nav", { class: "libnav" }, LIB_TABS.map(([n, label]) => h("a", { href: L.routeFormat({ name: n }), "aria-current": n === cur ? "page" : null }, label)));
  }
  function libPage(cur, ...kids) { return section("sec-library", libNav(cur), ...kids); }
  /** A record's page: its contents (shown from 1800 px, memo 122), the record, and what cites it. The contents are read from the record's
   * headings once the view has added them. */
  function libSplit(body, side) {
    const toc = h("nav", { class: "libtoc", "aria-label": "Contents" });
    setTimeout(() => {
      const heads = Array.from(body.querySelectorAll(".md h2, .md h3"));
      if (!heads.length) return;
      add(toc, h("h2", { class: "sec" }, "Contents"), h("ul", null, heads.map((x) => h("li", { class: x.tagName === "H3" ? "sub" : null },
        h("a", { href: "#", onclick: (ev) => { ev.preventDefault(); x.scrollIntoView({ block: "start" }); } }, x.textContent.replace(/¶\s*$/, "").trim())))));
    }, 0);
    return h("div", { class: "libsplit" }, toc, body, side);
  }
  const decHref = (id, label) => L.routeFormat({ name: "decision", id, h: label });
  const memoHref = (n) => L.routeFormat({ name: "memo", n });
  function citingHref(item) {
    const p = item.path;
    if (p.startsWith("thread/records/") && item.id) return L.routeFormat({ name: "record", id: item.id });
    if (p.startsWith("roadmap/nodes/") && item.id) return "/roadmap/#/node/" + encodeURIComponent(item.id);
    if (p.startsWith("docs/memos/") && item.id) return memoHref(item.id.slice(4));
    if (p.startsWith("decisions/") && item.id) return decHref(item.id);
    return L.routeFormat({ name: "files", path: p });
  }
  function libFail(page, res, what) { add(page, banner((res.body && res.body.error) || what + " did not load (" + res.status + ").")); }

  VIEWS.decisions = async (main, r, live) => {
    const res = await api("/api/library/decisions");
    if (!live()) return;
    const page = libPage("decisions", pageHead("Decisions", "decisions/: front matter as the thread store reads it; titles from the filename's slug"));
    add(main, page);
    if (!res.ok) { libFail(page, res, "The decisions"); return; }
    const d = res.body;
    const sel = h("select", { "aria-label": "Status" }, h("option", { value: "" }, "every status"), d.statuses.map((s) => h("option", { value: s }, s)));
    const tbody = h("tbody");
    for (const x of d.decisions) {
      add(tbody, h("tr", { "data-status": x.status || "" },
        h("td", null, x.id ? h("a", { href: decHref(x.id), "data-peek": x.id, class: "mono" }, x.id) : h("span", { class: "mono" }, x.path)),
        h("td", null, x.title, x.error ? h("div", { class: "small bad" }, "unparsed: " + x.error) : null),
        h("td", null, x.status ? statusPill(x.status) : "–"), h("td", { class: "mono small" }, x.date || "–"),
        h("td", { class: "num" }, String(x.clause_count)), h("td", { class: "num" }, String(x.amendments)), h("td", { class: "num" }, String(x.cited_by_count))));
    }
    sel.addEventListener("change", () => { for (const tr of tbody.children) tr.hidden = !!sel.value && tr.dataset.status !== sel.value; });
    add(page, h("div", { class: "bar" }, sel, h("span", { class: "muted small" }, d.decisions.length + " records")),
      d.problems.length ? banner(d.problems.length + " decision file(s) do not parse; they are listed with the reason.") : null,
      h("table", { class: "grid lib" }, h("thead", null, h("tr", null, ["id", "title", "status", "date", "clauses", "amendments", "cited by"].map((c) => h("th", null, c)))), tbody));
  };

  /** Anchors on the rendered record: the first heading or bold run that starts with each label the server's resolver accepted. */
  function clauseAnchors(root, labels) {
    const starts = (el, label) => { const t = el.textContent.trim(); return t.startsWith(label) && !/[0-9]/.test(t.charAt(label.length)); };
    for (const c of labels) {
      const el = Array.from(root.querySelectorAll("h1, h2, h3, h4, h5, h6, strong")).find((e) => !e.dataset.clause && starts(e, c.label));
      if (el) { el.dataset.clause = c.label; el.id = "clause-" + c.label; el.tabIndex = -1; el.title = c.label + " (line " + c.line + "): cite as " + "adr-… " + c.label; }
    }
  }
  function citedByEl(groups) {
    const box = h("section", { class: "citedby" }, h("h2", { class: "sec" }, "Cited by"));
    if (!groups.length) return add(box, h("p", { class: "empty" }, "Nothing cites this record."));
    for (const g of groups) {
      add(box, h("h3", null, g.group[0].toUpperCase() + g.group.slice(1) + " " + g.items.length));
      add(box, h("ul", null, g.items.map((it) => h("li", null, h("a", { href: citingHref(it), "data-peek": it.id || it.path, class: "mono" }, it.id || it.path),
        it.evidence.length ? h("div", { class: "small" }, "evidence: " + it.evidence.join(", ")) : null,
        it.done_when ? h("div", { class: "small" }, "done_when names this record") : null,
        it.lines.map((m) => h("div", { class: "small muted" }, h("span", { class: "mono" }, ":" + m.line + " "), m.text))))));
    }
    return box;
  }
  VIEWS.decision = async (main, r, live) => {
    const res = await api("/api/library/decision/" + encodeURIComponent(r.id));
    if (!live()) return;
    if (!res.ok) { const page = libPage("decisions", pageHead("No such decision", h("span", { class: "mono" }, r.id))); add(main, page); libFail(page, res, "The decision"); return; }
    const d = res.body;
    const body = h("div", { class: "libmain" }), side = h("aside");
    const page = libPage("decisions", pageHead(d.title, h("span", null, h("span", { class: "mono" }, d.id), "  ", d.status ? statusPill(d.status) : null, "  ", h("span", { class: "muted" }, d.date || "")),
      h("div", { class: "acts" }, h("a", { href: L.routeFormat({ name: "files", path: d.path }) }, d.path))), libSplit(body, side));
    add(main, page);
    if (d.error) { add(body, banner("Unparsed: " + d.error + ". Shown whole."), mdEl(d.content, d.path, selfHeading).el); add(side, citedByEl(d.cited_by)); return; }
    if (d.superseded_by.length) add(body, banner("Superseded: " + d.id + " → " + d.superseded_by.join(" → ") + ". The last is the record in force."));
    if (d.supersedes.length) add(body, banner("This record supersedes " + d.supersedes.join(", ") + ".", true));
    add(body, h("div", { class: "front" }, h("h2", { class: "sec" }, "Front matter"), kvOf(d.front)),
      d.links.length ? h("div", { class: "chips" }, h("span", { class: "muted small" }, "links "), d.links.map((x) => h("span", { class: "chip" }, idRef(x)))) : null,
      h("p", { class: "small muted" }, d.clauses.length ? d.clauses.length + " clause labels the evidence resolver accepts: " + d.clauses.map((c) => c.label).join(", ") + "."
        : "No clause label here is one the evidence resolver accepts (a bold run **D<n> or a heading D<n>), so evidence cannot cite a clause of this record."));
    for (const p of d.parts) {
      const md = mdEl(p.text, d.path, selfHeading).el;
      add(body, p.kind === "amendments" ? h("section", { class: "amendments" }, h("div", { class: "small muted" }, "Amendments: logged in place, CONVENTIONS section 8"), md) : md);
    }
    clauseAnchors(body, d.clauses);
    add(side, citedByEl(d.cited_by));
    if (r.h) setTimeout(() => { const el = body.querySelector('[data-clause="' + CSS.escape(r.h) + '"]'); if (el) { el.scrollIntoView({ block: "center" }); el.focus({ preventScroll: true }); el.classList.add("hl"); } else toast("No clause " + r.h + " here", true); }, 0);
  };

  VIEWS.memos = async (main, r, live) => {
    const res = await api("/api/library/memos");
    if (!live()) return;
    const page = libPage("memos", pageHead("Memos", "docs/memos/, newest first: the decision summary, the STATE line and the Brief: line where a memo has them"));
    add(main, page);
    if (!res.ok) { libFail(page, res, "The memos"); return; }
    const d = res.body, c = d.counts;
    add(page, h("p", { class: "small muted" }, c.memos + " memos: " + c.with_summary + " with a decision summary, " + c.with_state + " with a STATE line, " + c.unparsed + " following none of the three conventions (shown whole)."),
      h("table", { class: "grid lib" }, h("thead", null, h("tr", null, ["memo", "title", "brief", "first committed", "base", "tests", "dirty"].map((x) => h("th", null, x)))),
        h("tbody", null, d.memos.map((m) => h("tr", null, h("td", null, h("a", { href: memoHref(m.n), "data-peek": m.id, class: "mono" }, m.id)),
          h("td", null, m.title, m.has_summary ? null : h("span", { class: "muted small" }, "  no summary")), h("td", { class: "small" }, m.brief ? linkText(m.brief.length > 140 ? m.brief.slice(0, 139) + "…" : m.brief) : "–"),
          h("td", { class: "mono small" }, m.date || "not committed"), h("td", { class: "mono small" }, m.state ? m.state.base || "" : "–"),
          h("td", { class: "mono small" }, m.state ? m.state.tests || "" : "–"), h("td", { class: "small" }, m.state ? m.state.dirty || "" : "–"))))));
  };

  VIEWS.memo = async (main, r, live) => {
    const res = await api("/api/library/memo/" + encodeURIComponent(r.n));
    if (!live()) return;
    if (!res.ok) { const page = libPage("memos", pageHead("No such memo", "memo" + r.n)); add(main, page); libFail(page, res, "The memo"); return; }
    const d = res.body;
    const body = h("div", { class: "libmain" }), side = h("aside");
    add(main, libPage("memos", pageHead(d.title, h("span", null, h("span", { class: "mono" }, d.id), "  ", h("span", { class: "muted" }, d.date ? "first committed " + d.date : "not committed")),
      h("div", { class: "acts" }, h("a", { href: L.routeFormat({ name: "files", path: d.path }) }, d.path))), libSplit(body, side)));
    if (d.state) add(body, h("div", { class: "stateline mono small" }, Object.entries(d.state).map(([k, v]) => h("span", null, h("b", null, k), " " + v))));
    if (d.brief) add(body, h("p", { class: "small" }, h("b", null, "Brief: "), linkText(d.brief)));
    if (d.summary !== null) add(body, h("section", { class: "summary" }, h("h2", { class: "sec" }, "Decision summary"), mdEl(d.summary, d.path, selfHeading).el));
    else add(body, h("p", { class: "small muted" }, "This memo has no ## Decision summary section; it is shown whole below."));
    const md = mdEl(L.splitFrontMatter(d.content).body, d.path, selfHeading);
    add(body, h("h2", { class: "sec" }, "The memo"), md.el);
    if (r.h) setTimeout(() => scrollToHeading(md.el, r.h), 0);
    add(side, h("section", null, h("h2", { class: "sec" }, "Roadmap nodes it names " + d.nodes.length), d.nodes.length ? h("ul", null, d.nodes.map((n) => h("li", null, idRef(n)))) : h("p", { class: "empty" }, "None.")),
      h("section", null, h("h2", { class: "sec" }, "Records it names " + d.records.length), d.records.length ? h("ul", null, d.records.map((n) => h("li", null, h("a", { href: L.routeFormat({ name: "record", id: n }), "data-peek": n, class: "mono" }, n)))) : h("p", { class: "empty" }, "None.")));
    const toc = tocEl(md.toc);
    if (toc) add(side, h("section", null, toc));
  };

  VIEWS.briefs = async (main, r, live) => {
    const res = await api("/api/library/briefs");
    if (!live()) return;
    const page = libPage("briefs", pageHead("Briefs", "docs/briefs/ by track; each track's current brief as CLAUDE.md names it, with its LF-normalised sha256"));
    add(main, page);
    if (!res.ok) { libFail(page, res, "The briefs"); return; }
    for (const t of res.body.tracks) {
      add(page, h("h2", null, (t.track || "docs/briefs/") + "  ", h("span", { class: "muted" }, String(t.briefs.length))),
        h("table", { class: "grid lib" }, h("thead", null, h("tr", null, ["brief", "title", "sha256 (LF)", "cited by memos", "roadmap nodes"].map((x) => h("th", null, x)))),
          h("tbody", null, t.briefs.map((b) => h("tr", { class: b.current ? "cur" : null },
            h("td", null, h("a", { href: L.routeFormat({ name: "files", path: b.path }), "data-peek": b.path, class: "mono" }, b.path.split("/").pop()),
              b.current ? h("div", { class: "current small" }, "current", b.state_matches === false ? h("span", { class: "bad" }, ": docs/STATE.md has " + b.state_sha + "; run fy state") : b.state_matches ? ": matches docs/STATE.md" : "") : null),
            h("td", { class: "small" }, b.title), h("td", { class: "mono small" }, b.sha256.slice(0, 12), copyButton(b.sha256, "the hash")),
            h("td", { class: "small" }, b.memos.length ? h("details", null, h("summary", null, String(b.memos.length)), h("ul", null, b.memos.map((m) => {
              const id = m.split("/").pop().replace(/-.*$/, "").replace(/\.md$/, "");
              return h("li", null, /^memo[0-9]+[a-z]?$/.test(id) ? h("a", { href: memoHref(id.slice(4)), "data-peek": id }, id) : pathRef(m));
            }))) : "0"),
            h("td", { class: "small" }, b.nodes.length ? b.nodes.map((n) => [idRef(n), " "]) : "–"))))));
    }
  };

  /* T15: schemas as documentation (FreyjaLogic.schemaTable), checks, the catalog and requirements */
  const schemaHref = (id) => L.routeFormat({ name: "schema", id });
  VIEWS.schemas = async (main, r, live) => {
    const res = await api("/api/library/schemas");
    if (!live()) return;
    const page = libPage("schemas", pageHead("Schemas", "docs/schemas/: each JSON Schema as documentation, with the tracked files that declare it"));
    add(main, page);
    if (!res.ok) { libFail(page, res, "The schemas"); return; }
    const d = res.body;
    add(page, h("table", { class: "grid lib" }, h("thead", null, h("tr", null, ["schema", "title", "file", "declared by"].map((x) => h("th", null, x)))),
      h("tbody", null, d.schemas.map((s) => h("tr", null, h("td", null, h("a", { href: schemaHref(s.id), class: "mono" }, s.id)), h("td", null, s.title),
        h("td", null, pathRef(s.path)), h("td", { class: "num" }, String(s.declared_by.length)))))),
      d.other.length ? h("p", { class: "small muted" }, "Also in docs/schemas/, not a JSON Schema: ", d.other.map((o) => [pathRef(o.path), " (" + o.reason + ") "])) : null);
  };
  function schemaRowsEl(rows) {
    const tb = h("tbody");
    for (const row of rows) {
      add(tb, h("tr", { "data-depth": String(row.depth) }, h("td", { class: "nm mono", style: "padding-left:" + (row.depth * 18) + "px" }, row.name),
        h("td", { class: "mono small" }, row.type, row.ref ? h("div", { class: "muted" }, row.ref) : null), h("td", null, row.required ? "required" : ""),
        h("td", { class: "small mono" }, row.constraints.join("; ")), h("td", { class: "small" }, linkText(row.description), row.note ? h("div", { class: "muted" }, row.note) : null)));
      if (row.branches) add(tb, h("tr", { class: "brrow" }, h("td", { colspan: "5", style: "padding-left:" + ((row.depth + 1) * 18) + "px" }, branchesEl(row.branches))));
    }
    return h("table", { class: "grid schematable" }, h("thead", null, h("tr", null, ["name", "type", "", "constraints", "description"].map((x) => h("th", null, x)))), tb);
  }
  function branchesEl(branches) {
    const panel = h("div", { class: "brpanel" });
    const show = (i) => {
      tabs.querySelectorAll("button").forEach((b, j) => b.setAttribute("aria-pressed", i === j ? "true" : "false"));
      const b = branches[i];
      panel.replaceChildren(...[h("div", { class: "small muted" }, b.type + (b.constraints.length ? "; " + b.constraints.join("; ") : "")), b.description ? h("p", { class: "small" }, linkText(b.description)) : null,
        b.rows.length ? schemaRowsEl(b.rows) : null].filter(Boolean)); // replaceChildren would write a null as the word
    };
    const tabs = h("div", { class: "tabs", role: "group" }, branches.map((b, i) => h("button", { type: "button", onclick: () => show(i) }, b.label)));
    const box = h("div", { class: "branches" }, tabs, panel);
    show(0);
    return box;
  }
  VIEWS.schema = async (main, r, live) => {
    const res = await api("/api/library/schema?id=" + encodeURIComponent(r.id));
    if (!live()) return;
    if (!res.ok) { const page = libPage("schemas", pageHead("No such schema", h("span", { class: "mono" }, r.id))); add(main, page); libFail(page, res, "The schema"); return; }
    const d = res.body, t = L.schemaTable(JSON.parse(d.text)); // the file text keeps the authored order of properties (the response is key-sorted)
    const body = h("div", { class: "libmain" }), side = h("aside");
    add(main, libPage("schemas", pageHead(t.title || d.id, h("span", { class: "mono" }, d.id), h("div", { class: "acts" }, pathRef(d.path))), libSplit(body, side)));
    add(body, t.description ? h("p", null, linkText(t.description)) : null, t.closed ? h("p", { class: "small muted" }, "No keys other than these are allowed.") : null, schemaRowsEl(t.rows));
    if (t.branches.length) add(body, h("h2", null, "Conditional parts"), branchesEl(t.branches));
    add(side, h("section", { class: "declared" }, h("h2", { class: "sec" }, "Declared by " + d.declared_by.length),
      d.declared_by.length ? h("ul", null, d.declared_by.map((p) => h("li", null, pathRef(p)))) : h("p", { class: "empty" }, "No tracked file declares this schema.")));
  };
  VIEWS.checks = async (main, r, live) => {
    const res = await api("/api/library/checks");
    if (!live()) return;
    const page = libPage("checks", pageHead("Checks", "every check id: tier and last result from docs/STATE.md, its marker, its waivers and the nodes that name it"));
    add(main, page);
    if (!res.ok) { libFail(page, res, "The checks"); return; }
    const d = res.body;
    add(page, h("table", { class: "grid lib" }, h("thead", null, h("tr", null, ["check", "tier", "last result", "defined at", "waivers", "nodes"].map((x) => h("th", null, x)))),
      h("tbody", null, d.checks.map((c) => h("tr", { id: "check-" + c.id, "data-check": c.id }, h("td", { class: "mono" }, c.id), h("td", null, c.tier || h("span", { class: "muted" }, "not in docs/STATE.md")),
        h("td", null, c.result ? statusPill(c.result) : "–"),
        h("td", { class: "mono small" }, c.defined ? h("a", { href: L.routeFormat({ name: "files", path: c.defined.split(":")[0] }) }, c.defined) : h("span", { class: "muted" }, "no marker found")),
        h("td", { class: "small" }, c.waivers.length ? c.waivers.map((w) => h("div", null, (w.confirmed ? "confirmed" : "proposed") + ", review by " + w.review_by + ": ", linkText(String(w.reason)))) : "–"),
        h("td", { class: "small" }, c.nodes.length ? c.nodes.map((n) => [idRef(n), " "]) : "–"))))),
      h("p", { class: "small muted" }, d.waivers.length + " waiver(s) in ", pathRef(d.waivers_file), "."));
    if (r.h) setTimeout(() => { const el = page.querySelector('[data-check="' + CSS.escape(r.h) + '"]'); if (el) { el.scrollIntoView({ block: "center" }); el.classList.add("hl"); } }, 0);
  };
  VIEWS.catalog = async (main, r, live) => {
    const res = await api("/api/library/catalog");
    if (!live()) return;
    const page = libPage("catalog", pageHead("Catalog", "catalog/: each file with its front matter"));
    add(main, page);
    if (!res.ok) { libFail(page, res, "The catalog"); return; }
    const scalar = (v) => v === null || typeof v !== "object";
    add(page, h("table", { class: "grid lib" }, h("thead", null, h("tr", null, ["file", "front matter"].map((x) => h("th", null, x)))),
      h("tbody", null, res.body.files.map((f) => h("tr", null, h("td", null, pathRef(f.path)),
        h("td", { class: "small" }, f.error ? h("span", { class: "bad" }, f.error) : f.front ? Object.entries(f.front).filter(([, v]) => scalar(v)).slice(0, 8).map(([k, v]) => h("span", { class: "kvi" }, h("b", null, k), " " + String(v))) : h("span", { class: "muted" }, "none")))))));
  };
  VIEWS.requirements = async (main, r, live) => {
    const res = await api("/api/library/requirements");
    if (!live()) return;
    const page = libPage("requirements", pageHead("Requirements", "requirements/: req. records"));
    add(main, page);
    if (!res.ok) { libFail(page, res, "The requirements"); return; }
    const d = res.body;
    if (!d.records.length) add(page, h("p", { class: "empty" }, "None yet: no requirements/req.*.yaml file exists."), d.readme ? h("p", null, pathRef(d.readme)) : null);
    else add(page, h("table", { class: "grid lib" }, h("thead", null, h("tr", null, ["requirement", "file"].map((x) => h("th", null, x)))),
      h("tbody", null, d.records.map((x) => h("tr", null, h("td", null, idRef(x.id)), h("td", null, pathRef(x.path)))))));
  };
  /* ---------------------------------------------------------------- Home (T7) */
  const ROADMAP_ORDER = ["done", "in_progress", "active", "ready", "expandable", "blocked", "not_started", "unknown"];
  function stars() { try { const v = JSON.parse(pref("stars") || "[]"); return Array.isArray(v) ? v.filter((x) => typeof x === "string") : []; } catch (e) { return []; } }
  function setStar(key, on) { const s = new Set(stars()); if (on) s.add(key); else s.delete(key); pref("stars", JSON.stringify([...s].sort())); }
  function starButton(key) {
    const b = h("button", { type: "button", class: "star", title: "Star in this app (kept in this browser only)" });
    const show = () => { const on = stars().includes(key); b.textContent = on ? "★ starred" : "☆ star"; b.setAttribute("aria-pressed", on ? "true" : "false"); };
    b.addEventListener("click", () => { setStar(key, !stars().includes(key)); show(); });
    show();
    return b;
  }
  function num(v, label, warn, href) {
    const tile = h(href ? "a" : "div", { class: "num" + (warn ? " warn" : ""), href: href || null, style: href ? "display:block;color:inherit;text-decoration:none" : null }, h("div", { class: "v" }, String(v)), h("div", { class: "l" }, label));
    return tile;
  }
  function line(...kids) { return h("li", null, ...kids); }
  function idRef(id) { return refEl({ t: "id", s: id, id, kind: L.kindOf(id), found: !!S.known.ids[id] }); }
  function pathRef(p) { return refEl({ t: "path", s: p, path: p, dir: false }); }
  function group(title, items, empty) { return items && items.length ? h("div", { class: "group" }, h("h2", { class: "sec" }, title + "  ", h("span", { class: "muted" }, String(items.length))), h("ul", { class: "lines" }, items)) : null; }

  VIEWS.home = async (main, r, live) => {
    const [res, pinsRes, agentsRes] = await Promise.all([api("/api/ui/home"), api("/api/pins"), api("/api/ui/agents")]);
    if (!live()) return;
    const d = res.body;
    if (!res.ok || !d) { add(main, section("sec-home", banner("The front door did not load: " + ((d && d.error) || res.status)))); return; }
    const st = d.standing, need = d.needs, ch = d.changed;
    const page = section("sec-home");
    const grid = h("div", { class: "grid4" });
    add(main, add(page, grid));

    /* 1. where things stand */
    const p1 = h("section", { class: "panel", "aria-label": "Where things stand" }, h("h2", null, "Where things stand"));
    if (st.state) {
      const f = st.state.fields;
      add(p1, h("div", { class: "stateline", title: st.state.raw }, ["base", "brief", "snapshot", "tests", "dirty"].filter((k) => f[k] !== undefined).map((k) => h("span", { class: "f" }, h("b", null, k), f[k]))));
      const changed = st.changed_since_state.count;
      add(p1, h("p", { class: "small" }, "Last ", h("span", { class: "mono" }, "fy state"), ": ", st.state_date ? h("span", { title: st.state_date }, L.ago(st.state_date)) : "never committed",
        " · ", changed ? h("b", { style: "color:var(--c-blocked)" }, "the tree has changed since (" + changed + " files)") : h("span", null, "the tree is unchanged since"),
        changed ? [" ", cmd("python tools/fy state")] : null));
    } else add(p1, h("p", { class: "empty" }, "docs/STATE.md has no STATE line."));
    add(p1, h("dl", { class: "kv" },
      st.briefs.map((b) => [h("dt", null, b.track + " brief"), h("dd", null, b.tracked ? pathRef(b.path) : h("span", { class: "mono" }, b.path + " (not tracked)"))]),
      st.newest_memo ? [h("dt", null, "newest memo"), h("dd", null, idRef(st.newest_memo.id), " ", h("span", { class: "muted" }, st.newest_memo.title))] : null));
    if (st.roadmap) {
      const rmc = st.roadmap;
      add(p1, h("div", { class: "nums" }, num(rmc.nodes, "roadmap nodes", false, "/roadmap/"), num(rmc.frontier, "on the frontier", false, "/roadmap/"),
        num(rmc.active.length, "active leaves"), num(rmc.errors + rmc.warnings, "roadmap problems", rmc.errors > 0)),
        h("div", { class: "small", style: "display:flex;flex-wrap:wrap;gap:4px 10px;margin-bottom:8px" }, ROADMAP_ORDER.filter((s) => rmc.counts[s]).map((s) => h("span", null, statusPill(s), " ", String(rmc.counts[s])))));
      if (rmc.active.length) add(p1, group("Active leaves", rmc.active.map((a) => line(idRef(a.id), h("span", null, a.title)))));
    }
    if (st.thread) {
      const t = st.thread;
      add(p1, h("div", { class: "nums" }, num(t.records, "thread records", false, "#/files/thread%2FSTATUS.md"), num(t.work_items, "work items"), num(t.rework, "rework", t.rework > 0),
        num(t.errors + t.warnings, "thread problems", t.errors > 0)),
        h("div", { class: "small muted" }, Object.entries(t.by_kind).map(([k, n]) => n + " " + k.replace("_", " ")).join(" · ")));
    }

    /* 2. needs Joe */
    const p2 = h("section", { class: "panel", "aria-label": "Needs Joe" }, h("h2", null, "Needs Joe"));
    const ds = need.decision_summary;
    if (ds && ds.markdown) {
      const md = mdEl(ds.markdown, ds.path, (s) => L.routeFormat({ name: "files", path: ds.path, h: s }));
      add(p2, h("div", { class: "summary" }, h("div", { class: "small muted", style: "margin-bottom:4px" }, idRef(ds.memo), " · decision summary"), md.el));
    } else if (ds) add(p2, h("p", { class: "empty" }, ds.memo + " has no Decision summary section."));
    const groups = [
      group("Proposed decisions", need.proposed_decisions.map((x) => line(idRef(x.id), h("span", null, x.title), x.nodes.length ? h("span", { class: "muted small" }, "cited by ", x.nodes.map((n) => idRef(n))) : null))),
      group("Sign-off candidates (manual leaves, ready or active)", need.manual_leaves.map((x) => line(statusPill(x.status), idRef(x.id), h("span", null, x.title)))),
      group("Stamps outstanding", need.awaiting_stamps.map((x) => line(idRef(x.id), "awaits", idRef(x.work), cmd(x.command)))),
      group("Rework queue", need.rework.map((x) => line(statusPill(x.status), idRef(x.id), h("span", { class: "muted" }, x.moved + " moved"), cmd(x.command)))),
      group("Unsourced consumption", need.unsourced.map((x) => line(h("span", { class: "mono small" }, x.code), linkText(x.message)))),
      group("Budgets over", need.budgets_over.map((x) => line(h("b", null, "OVER"), x.segment.startsWith("seg.") ? idRef(x.segment) : x.segment, h("span", { class: "muted" }, x.claimed_kg + " kg claimed of " + x.target_kg)))),
      group("Waivers past review", need.waivers.filter((w) => Date.parse(w.review_by) < Date.now()).map((w) => line(idRef(w.check), h("span", { class: "muted" }, "review by " + w.review_by)))),
      group("Roadmap problems", need.roadmap_problems.map((x) => line(h("b", null, x.level), h("span", { class: "mono small" }, x.code), linkText(x.message)))),
      group("Thread problems", need.thread_problems.map((x) => line(h("b", null, x.level), h("span", { class: "mono small" }, x.code), linkText(x.message)))),
    ].filter(Boolean);
    add(p2, groups);
    const clear = [["proposed decisions", need.proposed_decisions], ["stamps outstanding", need.awaiting_stamps], ["rework", need.rework], ["unsourced consumption", need.unsourced],
      ["budgets over", need.budgets_over], ["waivers past review", need.waivers.filter((w) => Date.parse(w.review_by) < Date.now())], ["roadmap problems", need.roadmap_problems], ["thread problems", need.thread_problems]]
      .filter(([, v]) => !v.length).map(([k]) => k);
    add(p2, h("p", { class: "small muted", style: "margin-top:10px" }, groups.length || (ds && ds.markdown) ? "None: " + clear.join(", ") + "." : "Nothing needs you: " + clear.join(", ") + " are all empty."));

    /* 3. what changed */
    const p3 = h("section", { class: "panel", "aria-label": "What changed" }, h("h2", null, "What changed", h("span", { class: "n" }, "the last " + ch.commits.length + " commits")));
    if (ch.dirty.length || ch.untracked.length) add(p3, h("div", { class: "group", style: "margin:0 0 8px" }, h("h2", { class: "sec" }, "Uncommitted"),
      h("ul", { class: "lines" }, ch.dirty.map((p) => line(h("span", { class: "dirty" }, "M"), S.known.paths.has(p) ? pathRef(p) : h("span", { class: "mono" }, p))),
        ch.untracked.map((p) => line(h("span", { class: "muted" }, "?"), h("span", { class: "mono small" }, p))))));
    const seen = pref("lastSeenHead");
    const seenAt = ch.commits.findIndex((c) => seen && seen.startsWith(c.hash));
    ch.commits.forEach((c, i) => {
      const files = Object.values(c.files).flat();
      const areas = L.groupByArea(files);
      const isNew = seen !== null && (seenAt < 0 || i < seenAt);
      const det = h("details", null, h("summary", { class: "small muted" }, files.length + " files"), h("ul", { class: "lines small" }, files.map((p) => line(S.known.paths.has(p) ? pathRef(p) : h("span", { class: "mono" }, p + " (gone)")))));
      add(p3, h("div", { class: "commit" + (isNew ? " new" : ""), title: isNew ? "new since this browser last looked" : null },
        h("div", null, h("span", { class: "subj" }, linkText(c.subject))),
        h("div", { class: "small muted" }, h("span", { class: "mono" }, c.hash), " · ", h("span", { title: c.date }, L.ago(c.date)), " · ", c.author, isNew ? h("b", { style: "color:var(--thread)" }, " · new") : null),
        h("div", { class: "areas" }, Object.entries(areas).map(([a, ps]) => h("span", { class: "area", title: ps.join("\n") }, a + " " + ps.length))), det));
    });
    if (d.standing.head) pref("lastSeenHead", d.standing.head);

    /* 4. pinned */
    const p4 = h("section", { class: "panel", "aria-label": "Pinned" }, h("h2", null, "Pinned"));
    const pins = (pinsRes.body && pinsRes.body.pins) || [];
    add(p4, h("div", { class: "group", style: "margin-top:0" }, h("h2", { class: "sec" }, "Roadmap pins"), pins.length ? h("ul", { class: "lines" }, pins.map((i) => line(idRef(i)))) : h("p", { class: "empty" }, "None. Pin nodes on the roadmap page (p).")));
    const st_ = stars();
    add(p4, h("div", { class: "group" }, h("h2", { class: "sec" }, "Starred here"), st_.length ? h("ul", { class: "lines" }, st_.map((k) => line(S.known.paths.has(k) ? pathRef(k) : idRef(k), h("button", { type: "button", class: "copy", title: "Unstar", onclick: () => { setStar(k, false); render(); } }, "✕"))))
      : h("p", { class: "empty" }, "None. Star a file from its page; stars stay in this browser.")));

    add(grid, h("div", { class: "col" }, p1, p3), h("div", { class: "col" }, p2), h("div", { class: "col agentscol" }, agentsPanel(st, agentsRes), p4)); // each column its own stack: a long panel never leaves a gap beside it
  };

  /** Home's third column (memo 122): what each agent role is doing, from the same refs as the Agents tab, with links to it. */
  function agentsPanel(st, res) {
    const p = h("section", { class: "panel agents", "aria-label": "Agents" },
      h("h2", null, "Agents", h("span", { class: "n" }, h("a", { href: "#/agents" }, "the Agents tab →"))));
    const role = (name, what, charter, ...body) => h("div", { class: "role", "data-role": name.toLowerCase() },
      h("h3", null, h("a", { href: L.routeFormat({ name: "files", path: charter }) }, name), h("span", { class: "muted small" }, " · " + what)), ...body);
    const d = res && res.ok ? res.body : null;
    const goals = d ? d.goals : [], audit = d && d.audits.length ? d.audits.reduce((a, b) => (b.age_s < a.age_s ? b : a)) : null; // the newest audit branch
    const memos = st.recent_memos || (st.newest_memo ? [st.newest_memo] : []);
    const verdictText = (v) => ["upheld", "weakened", "refuted", "untested", "none"].filter((k) => v && v[k]) // the server's JSON sorts keys
      .map((k) => v[k] + " " + (k === "none" ? "without a verdict" : k)).join(" · ") || "no approach yet";
    add(p, h("div", { class: "roles" },
      role("Hephaestus", "builder", "docs/agents/hephaestus.md",
        h("ul", { class: "lines" }, st.briefs.map((b) => line(h("span", { class: "muted small" }, b.track), b.tracked ? pathRef(b.path) : h("span", { class: "mono small" }, b.path + " (not tracked)")))),
        memos.length ? h("ul", { class: "lines memos" }, memos.map((m) => line(idRef(m.id), h("span", { class: "small" }, m.title)))) : h("p", { class: "empty" }, "No memo yet.")),
      role("Daedalus", "researcher", "docs/agents/daedalus.md",
        !d ? h("p", { class: "empty" }, "The goal branches did not load.") : goals.length ? h("ul", { class: "lines" }, goals.map((g) => line(
          h("a", { href: "#/agents/" + g.goal, "data-goal": g.goal }, g.goal), h("span", { class: "pill" }, g.phase || "no phase"),
          h("span", { class: "muted small" }, (g.rounds === null || g.rounds === undefined ? "" : g.rounds + " rounds · ") + g.approaches + " approaches · " + g.age),
          g.problems.length ? h("b", { class: "bad small" }, g.problems.length + " problem" + (g.problems.length > 1 ? "s" : "")) : null)))
          : h("p", { class: "empty" }, "No exp/daedalus-* branch here.")),
      role("Athena", "referee", "docs/agents/athena.md",
        !d ? h("p", { class: "empty" }, "The goal branches did not load.") : goals.length ? h("ul", { class: "lines" }, goals.map((g) => line(
          h("a", { href: "#/agents/" + g.goal }, g.goal), h("span", { class: "small" }, verdictText(g.verdicts)),
          g.models && g.models.athena ? h("span", { class: "muted small" }, "on " + g.models.athena) : null)))
          : h("p", { class: "empty" }, "Nothing to referee.")),
      role("Heimdall", "auditor", "docs/agents/heimdall.md",
        !d ? h("p", { class: "empty" }, "The audit branches did not load.") : audit ? [
          h("p", { class: "small" }, h("a", { href: audit.file ? "#/agents/file?ref=" + encodeURIComponent(audit.branch) + "&path=" + encodeURIComponent(audit.file) : "#/agents", "data-audit": audit.branch }, audit.branch),
            " ", h("span", { class: "pill" }, audit.merged ? "merged" : "open"), h("span", { class: "muted" }, " · " + audit.total + " ranked findings · " + audit.age)),
          audit.findings.length ? h("ol", { class: "lines small findings" }, audit.findings.slice(0, 3).map((f) => h("li", null, h("b", null, f.severity), " ", linkText(String(f.location).replace(/`/g, "")),
            h("span", { class: "muted" }, " · " + f.owner)))) : null]
          : h("p", { class: "empty" }, "No audit/* branch here."))),
      d ? h("p", { class: "small muted" }, "As this clone's remote-tracking refs have them; to update: ", cmd(d.fetch)) : null);
    return p;
  }

  /* ---------------------------------------------------------------- Files (T5) */
  const FILES = { open: new Set(), recent: null, schemas: new Map(), treeScroll: 0 };
  const ARRAY_SHOWN = 20; // items of a long array shown before "and k more" (the brief)
  const KIND_MARK = { generated: ["◆", "gen"], authored: ["●", "auth"], event: ["◇", "evt"], imported: ["■", "imp"], unmarked: ["○", "unm"] };
  function codeText(text) { // `code` marks in a CONVENTIONS cell, as code elements; everything else as text
    return String(text || "").split("`").map((s, i) => (i % 2 ? h("code", null, s) : s));
  }
  function kindSection(d) {
    const f = d.kind_from;
    const why = !f ? "No banner, no kinds-table pattern and no authored or generated directory row covers this file: a gap in CONVENTIONS section 2."
      : f.source === "banner" ? "Its first line carries the GENERATED banner (CONVENTIONS section 4)."
      : f.source === "table" ? ["CONVENTIONS section 2, kinds table: ", h("code", null, f.pattern), " is ", h("b", null, d.kind), "."]
      : ["CONVENTIONS section 2, the layout row ", h("code", null, f.dir), " (", h("b", null, d.kind), ")."];
    return h("section", null, h("h2", { class: "sec" }, "Kind"), h("p", { class: "small" }, kindBadge(d.kind, d.banner), " ", why),
      f && f.source === "table" && f.made_by ? h("p", { class: "small" }, "Made by: ", codeText(f.made_by)) : null);
  }
  async function recentPaths() {
    if (FILES.recent) return FILES.recent;
    const r = await api("/api/ui/commits?n=10");
    const s = new Set();
    for (const c of (r.body && r.body.commits) || []) for (const fs of Object.values(c.files)) fs.forEach((f) => s.add(f));
    FILES.recent = s;
    return s;
  }
  function hideGenerated() { return pref("hideGenerated") === "1"; }
  function visibleFiles() { return (S.index ? S.index.files : []).filter((f) => !hideGenerated() || f.kind !== "generated"); }
  function kindMark(kind) { const [g, c] = KIND_MARK[kind] || ["?", "unm"]; return h("span", { class: "mk " + c, title: kind, "aria-label": kind }, g); }
  function fileRow(f, recent, cur) {
    return h("div", { class: "row" + (f.path === cur ? " cur" : "") }, h("span", { class: "tog" }), kindMark(f.kind),
      h("a", { class: "nm", href: L.routeFormat({ name: "files", path: f.path }), title: f.path }, f.path.split("/").pop()),
      f.dirty ? h("span", { class: "dirty", title: "uncommitted changes" }, "M") : null,
      recent.has(f.path) ? h("span", { class: "recent", title: "changed in the last 10 commits" }, "●") : null,
      h("span", { class: "meta" }, L.fmtBytes(f.size)));
  }
  function treeList(node, recent, cur, depth) {
    const ul = h("ul");
    for (const d of node.dirs) {
      const open = FILES.open.has(d.path);
      const desc = S.index.dirs[d.path];
      const li = h("li");
      const tog = h("button", { class: "tog", type: "button", "aria-expanded": open ? "true" : "false", "aria-label": (open ? "Collapse " : "Expand ") + d.path,
        onclick: () => { if (FILES.open.has(d.path)) FILES.open.delete(d.path); else FILES.open.add(d.path); render(); } }, open ? "▾" : "▸");
      add(li, h("div", { class: "row" + (d.path === cur ? " cur" : ""), style: "padding-left:" + depth * 12 + "px" }, tog,
        h("a", { class: "nm", href: L.routeFormat({ name: "files", path: d.path }), title: desc ? desc.description : d.path }, d.name + "/"),
        h("span", { class: "meta" }, d.count)));
      if (open) add(li, treeList(d, recent, cur, depth + 1));
      ul.append(li);
    }
    for (const f of node.files) { const row = fileRow(f, recent, cur); row.style.paddingLeft = depth * 12 + "px"; ul.append(h("li", null, row)); }
    return ul;
  }
  VIEWS.files = async (main, r, live) => {
    const wrap = h("div", { class: "sec-files" });
    add(main, wrap);
    const recent = await recentPaths();
    if (!live()) return;
    const parts = (r.path || "").split("/");
    for (let i = 1; i < parts.length + (S.known.dirs.has(r.path) ? 1 : 0); i++) FILES.open.add(parts.slice(0, i).join("/"));
    const tree = L.treeOf(visibleFiles());
    const hide = h("input", { type: "checkbox", id: "hidegen", onchange: (ev) => { pref("hideGenerated", ev.target.checked ? "1" : null); render(); } });
    hide.checked = hideGenerated();
    const treeEl = h("div", { class: "tree", "aria-label": "Tracked files" },
      h("div", { class: "tools" }, h("label", { for: "hidegen", class: "small" }, hide, " hide generated"),
        h("span", { class: "small muted", style: "margin-left:auto" }, S.index.files.length + " tracked")),
      treeList(tree, recent, r.path, 0));
    const content = h("div", { class: "content" });
    add(wrap, treeEl, content);
    treeEl.scrollTop = FILES.treeScroll;
    treeEl.addEventListener("scroll", () => { FILES.treeScroll = treeEl.scrollTop; });
    if (!r.path || S.known.dirs.has(r.path)) return dirPage(content, r.path || "", recent);
    if (S.known.paths.has(r.path)) return filePage(content, r, recent, live);
    add(content, section("", pageHead("Not a tracked file", h("span", { class: "mono" }, r.path)),
      h("p", null, "The app serves only the files git tracks. ", h("a", { href: L.routeFormat({ name: "search", q: r.path }) }, "Search for it"), ".")));
  };

  function dirPage(content, dir, recent) {
    const node = L.subtree(L.treeOf(visibleFiles()), dir);
    const desc = dir ? S.index.dirs[dir] : null;
    const page = section("", pageHead(dir ? dir + "/" : "The repository", desc ? desc.description : dir ? h("span", { class: "muted" }, "No CONVENTIONS section 2 row describes this directory.") : (S.index.files.length + " tracked files"),
      dir ? h("div", { class: "small muted" }, desc ? ["CONVENTIONS section 2: ", h("b", null, desc.kind)] : null, dir ? copyButton(dir, "the path") : null) : null));
    if (!dir && S.index.layout_problems && S.index.layout_problems.length) add(page, banner("CONVENTIONS section 2: " + S.index.layout_problems.join("; ")));
    if (!dir && S.index.kind_problems && S.index.kind_problems.length) add(page, h("div", { class: "banner" }, "CONVENTIONS section 2, kinds of tracked file:", h("ul", null, S.index.kind_problems.map((p) => h("li", null, p)))));
    if (!node) { add(content, add(page, h("p", { class: "empty" }, "Nothing here is tracked."))); return; }
    const t = h("table", { class: "grid dirlist" }, h("tr", null, h("th", null, "name"), h("th", null, "kind"), h("th", null, "size"), h("th", null, "")));
    for (const d of node.dirs) {
      const dd = S.index.dirs[d.path];
      add(t, h("tr", null, h("td", { class: "d" }, h("a", { href: L.routeFormat({ name: "files", path: d.path }) }, d.name + "/")),
        h("td", { class: "small muted" }, d.count + " files"), h("td", { class: "small muted nowrap" }, L.fmtBytes(d.size)), h("td", { class: "small" }, dd ? dd.description : "")));
    }
    for (const f of node.files) {
      add(t, h("tr", null, h("td", null, h("a", { href: L.routeFormat({ name: "files", path: f.path }), "data-peek": f.path }, f.path.split("/").pop()),
        f.dirty ? h("span", { class: "dirty", title: "uncommitted changes" }, " M") : null, recent.has(f.path) ? h("span", { class: "recent", title: "changed in the last 10 commits", style: "color:var(--thread)" }, " ●") : null),
        h("td", null, kindBadge(f.kind, f.banner)), h("td", { class: "small muted nowrap" }, L.fmtBytes(f.size)), h("td", { class: "small mono" }, f.schema || "")));
    }
    add(content, add(page, t));
  }

  async function filePage(content, r, recent, live) {
    const res = await api("/api/ui/file?path=" + encodeURIComponent(r.path));
    if (!live()) return;
    const d = res.body || {};
    const meta = S.fileMeta.get(r.path) || d;
    const head = h("div", { class: "filehead" },
      h("div", { class: "path" }, r.path, copyButton(r.path, "the path"), " ", starButton(r.path)),
      h("div", { class: "facts" }, kindBadge(d.kind || meta.kind, d.banner), h("span", null, L.fmtBytes(d.size)),
        d.schema ? h("span", null, "schema ", d.schema_file ? h("a", { href: L.routeFormat({ name: "files", path: d.schema_file }), "data-peek": d.schema }, d.schema) : h("span", { class: "mono" }, d.schema + " (no schema file declares this $id)")) : null,
        d.dirty ? h("span", { class: "dirty" }, "uncommitted changes") : null, recent.has(r.path) ? h("span", { style: "color:var(--thread)" }, "● changed in the last 10 commits") : null),
      d.banner ? h("div", { class: "bannerline", title: "the generated-file banner" }, "GENERATED by " + (d.banner.tool || "?") + (d.banner.inputs ? "  ·  inputs " + d.banner.inputs : "") + "  ·  do not edit; change the inputs and rebuild") : null,
      (d.kind_problems || []).map((p) => banner(p)));
    const body = h("div", { class: "body" });
    const side = h("aside", { class: "side" });
    add(content, h("div", { class: "filepage" }, head, body, side));
    if (res.status === 413) { add(body, banner("Too large to show here: " + L.fmtBytes(d.size) + ". Open it in the editor.")); }
    else if (!res.ok) { add(body, banner("Could not read the file: " + (d.error || res.status))); }
    else await fileBody(body, side, r, d);
    fileSide(side, r, d);
  }

  async function fileBody(body, side, r, d) {
    const p = r.path, ext = (p.split(".").pop() || "").toLowerCase();
    if (d.work_output) add(body, ...workOutputPanel(d.work_output)); // T11: the primary view; the whole-file comparison below stays
    if (d.consumes_check) add(body, consumesPanel(d.consumes_check));
    if (d.binary) {
      if (ext === "png" || ext === "svg") add(body, h("img", { src: "/api/ui/file?path=" + encodeURIComponent(p) + "&raw=1", alt: p, style: "max-width:100%;border:1px solid var(--line);border-radius:4px;background:#fff" }));
      if (ext === "stl" && d.stl) add(body, stlPanel(d.stl));
      add(body, h("dl", { class: "kv", style: "margin-top:12px" }, h("dt", null, "sha256"), h("dd", { class: "mono" }, d.sha256, copyButton(d.sha256, "the hash"))));
      return;
    }
    if (ext === "svg") add(body, h("img", { src: "/api/ui/file?path=" + encodeURIComponent(p) + "&raw=1", alt: p, style: "max-width:100%;margin-bottom:12px" }));
    if (ext === "md") {
      if (d.front_matter) add(body, d.front_matter.error ? banner("Front matter does not parse: " + d.front_matter.error) : h("div", { class: "front" }, h("h2", { class: "sec" }, "Front matter"), kvOf(d.front_matter.data)));
      const md = mdEl(L.splitFrontMatter(d.content).body, p, selfHeading);
      add(body, md.el);
      const toc = tocEl(md.toc);
      if (toc) side.prepend(h("section", null, toc));
      if (r.h) setTimeout(() => scrollToHeading(md.el, r.h), 0);
      return;
    }
    if (ext === "json" || ext === "yaml" || ext === "yml") {
      if (d.parse_error) { add(body, banner("Does not parse: " + d.parse_error)); add(body, linesView(d.content)); return; }
      const data = ext === "json" ? JSON.parse(d.content) : d.data;
      const dview = DATA_VIEWS[d.schema];
      if (dview && !r.at && r.view !== "tree") { // T16: a view chosen by the declared schema; ?view=tree or ?at= shows the tree
        const sres = await api("/api/library/schema?id=" + encodeURIComponent(d.schema));
        let sdoc = null;
        try { sdoc = sres.ok && sres.body ? JSON.parse(sres.body.text) : null; } catch (e) { sdoc = null; }
        add(body, h("div", { class: "small muted", style: "margin-bottom:6px" }, "A view of this file read from its schema ", h("a", { href: L.routeFormat({ name: "schema", id: d.schema }) }, d.schema),
          ". Every value links to its pointer. ", h("a", { href: L.routeFormat({ name: "files", path: p, view: "tree" }) }, "Show the tree")));
        add(body, dview(p, data, sdoc));
        return;
      }
      if (dview) add(body, h("div", { class: "small muted", style: "margin-bottom:6px" }, h("a", { href: L.routeFormat({ name: "files", path: p }) }, "Show the data view"), " (" + d.schema + ")"));
      let schema = null;
      if (d.schema_file) schema = await schemaOf(d.schema_file);
      add(body, h("div", { class: "small muted", style: "margin-bottom:6px" }, "Click a key to copy its address. ", schema ? "Hover a key for its description from " + d.schema_file + "." : ""));
      const tree = jsonTree(data, p, schema, r.at);
      add(body, tree);
      if (r.at) setTimeout(() => { const el = tree.querySelector("li.hl"); if (el) el.scrollIntoView({ block: "center" }); else toast("No value at " + r.at, true); }, 0);
      return;
    }
    if (ext === "csv" && d.table) { add(body, csvView(d.table, p, r.at)); return; }
    add(body, linesView(d.content));
  }

  /* ---------------------------------------------------------------- data views (T16)
   * Each view reads its fields from the schema and the file. Every value shown is one element carrying `data-ptr`: a number, a boolean or
   * null is a link to its pointer (the tree at ?at=), a string is linked text. Labels written here carry no digits, so a walk can check
   * that every number on the page is a value of the file (tests/test_ui_data.py, G-C6). */
  const SIG = 6; // significant digits shown
  function fmtNum(v) { return Number.isInteger(v) ? String(v) : String(Number(v.toPrecision(SIG))); }
  function binder(path, data, schema) {
    const get = (toks) => toks.reduce((o, t) => (o === null || o === undefined ? undefined : o[t]), data);
    const ptrOf = (toks) => L.pointerOf(toks.map(String));
    const isNums = (x) => Array.isArray(x) && x.length > 0 && x.every((n) => typeof n === "number" || n === null);
    const isRows = (x) => Array.isArray(x) && x.length > 0 && x.every((o) => o && typeof o === "object" && !Array.isArray(o));
    const B = { get, ptrOf, path, schema };
    B.v = (toks) => { // one scalar value
      const x = get(toks), ptr = ptrOf(toks);
      if (x === undefined) return h("span", { class: "muted" }, "absent");
      if (typeof x === "string") return h("span", { class: "dv str", "data-ptr": ptr, "data-kind": "str", title: path + "#" + ptr }, linkText(x));
      const kind = x === null ? "null" : typeof x === "number" ? "num" : "bool";
      return h("a", { class: "dv " + kind, href: L.routeFormat({ name: "files", path, at: ptr }), "data-ptr": ptr, "data-kind": kind, title: path + "#" + ptr },
        x === null ? "–" : kind === "num" ? fmtNum(x) : String(x));
    };
    B.cell = (toks) => { // a value of any shape, compact
      const x = get(toks);
      if (isNums(x)) return h("span", { class: "vec" }, "[", x.map((_, i) => [i ? ", " : "", B.v(toks.concat([i]))]), "]");
      if (Array.isArray(x)) return x.length ? h("span", { class: "arr" }, x.map((_, i) => h("div", null, B.cell(toks.concat([i]))))) : h("span", { class: "muted" }, "none");
      if (x && typeof x === "object") return h("span", { class: "obj" }, Object.keys(x).map((k) => h("span", { class: "kvi" }, h("i", { class: "dk" }, k), " ", B.cell(toks.concat([k])))));
      return B.v(toks);
    };
    B.table = (toks, cols) => { // an array of objects; columns from the schema where given, else the union of keys in order
      const rows = get(toks) || [];
      const keys = cols || [...new Set(rows.flatMap((o) => Object.keys(o || {})))];
      return h("div", { class: "tw" }, h("table", { class: "grid dvt" }, h("thead", null, h("tr", null, keys.map((k) => h("th", { class: "dk" }, k)))),
        h("tbody", null, rows.map((_, i) => h("tr", { class: get(toks.concat([i, "governs"])) === true ? "gov" : null }, keys.map((k) => h("td", null, B.cell(toks.concat([i, k])))))))));
    };
    B.gen = (toks, skip) => { // anything, laid out: objects as definition lists, arrays of objects as tables
      const x = get(toks);
      if (isRows(x)) return B.table(toks);
      if (!x || typeof x !== "object" || Array.isArray(x)) return B.cell(toks);
      const dl = h("dl", { class: "kv dvk" });
      for (const k of Object.keys(x)) if (!(skip || []).includes(k)) add(dl, h("dt", { class: "dk" }, k), h("dd", null, B.gen(toks.concat([k]))));
      return dl;
    };
    B.props = (defPath) => { // the property names of a schema definition, in the schema's order
      let s = schema;
      for (const t of defPath) s = s && s[t];
      return s && s.properties ? Object.keys(s.properties) : null;
    };
    return B;
  }
  function dvSection(title, ...kids) { return h("section", { class: "dvs" }, h("h2", null, title), ...kids); }
  function lineChart(B, series, xLabel, yLabel) { // series: [{label el, xs toks, ys: [toks per point]}]
    const W = 560, H = 260, M = { l: 54, r: 12, t: 10, b: 36 };
    const pts = series.map((s) => (B.get(s.xs) || []).map((x, i) => [x, B.get(s.ys(i))]).filter(([x, y]) => typeof x === "number" && typeof y === "number"));
    const all = pts.flat();
    if (!all.length) return h("p", { class: "empty" }, "No points.");
    const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
    let [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(0, ...ys), Math.max(...ys)];
    if (x1 === x0) x1 = x0 + 1;
    if (y1 === y0) y1 = y0 + 1;
    const sx = (x) => M.l + (x - x0) / (x1 - x0) * (W - M.l - M.r), sy = (y) => H - M.b - (y - y0) / (y1 - y0) * (H - M.t - M.b);
    const ticks = (a, b, n) => { const step = Math.pow(10, Math.floor(Math.log10((b - a) / n))); const k = [1, 2, 5, 10].find((m) => (b - a) / (step * m) <= n) * step; const out = []; for (let t = Math.ceil(a / k) * k; t <= b + 1e-9; t += k) out.push(+t.toPrecision(10)); return out; };
    const svg = sv("svg", { viewBox: `0 0 ${W} ${H}`, class: "chart", role: "img", "aria-label": yLabel + " against " + xLabel });
    for (const t of ticks(x0, x1, 8)) svg.append(sv("line", { x1: sx(t), x2: sx(t), y1: M.t, y2: H - M.b, class: "grid" }), sv("text", { x: sx(t), y: H - M.b + 14, class: "tick", "text-anchor": "middle" }, String(t)));
    for (const t of ticks(y0, y1, 6)) svg.append(sv("line", { x1: M.l, x2: W - M.r, y1: sy(t), y2: sy(t), class: "grid" }), sv("text", { x: M.l - 6, y: sy(t) + 4, class: "tick", "text-anchor": "end" }, String(t)));
    svg.append(sv("text", { x: (M.l + W - M.r) / 2, y: H - 4, class: "axl", "text-anchor": "middle" }, xLabel), sv("text", { x: 12, y: (M.t + H - M.b) / 2, class: "axl", "text-anchor": "middle", transform: `rotate(-90 12 ${(M.t + H - M.b) / 2})` }, yLabel));
    pts.forEach((p, i) => svg.append(sv("polyline", { points: p.map(([x, y]) => sx(x).toFixed(1) + "," + sy(y).toFixed(1)).join(" "), class: "s" + (i % 6), "data-series": String(i) })));
    return h("figure", { class: "chartw" }, svg, h("figcaption", null, series.map((s, i) => h("span", { class: "lg s" + (i % 6) }, h("i"), s.label))));
  }

  function charView(path, data, schema) {
    const B = binder(path, data, schema), root = h("div", { class: "dataview", "data-schema": "segment-characterization/1" });
    const keys = (toks) => Object.keys(B.get(toks) || {});
    add(root, B.gen([], ["anchors", "interfaces", "load_cases", "rom", "volume", "open", "consumes", "generated_by", "inputs"]));
    add(root, dvSection("Anchors", h("div", { class: "tw" }, h("table", { class: "grid dvt" }, h("thead", null, h("tr", null, ["anchor", "position (mm)", "error bar", "definition"].map((x) => h("th", null, x)))),
      h("tbody", null, keys(["anchors"]).map((k) => h("tr", null, h("td", { class: "dk" }, k), h("td", null, B.cell(["anchors", k, "position", "mm"])), h("td", null, B.cell(["anchors", k, "position", "bar"])),
        h("td", { class: "small" }, B.cell(["anchors", k, "definition"])))))))));
    add(root, dvSection("Interface frames", ...keys(["interfaces"]).map((k) => h("div", { class: "dvsub" }, h("h3", { class: "dk" }, k),
      h("dl", { class: "kv dvk" }, h("dt", null, "anchor"), h("dd", null, B.cell(["interfaces", k, "anchor"])), h("dt", null, "joint station (mm)"), h("dd", null, B.cell(["interfaces", k, "joint_station_mm"])),
        h("dt", null, "origin (mm)"), h("dd", null, B.cell(["interfaces", k, "frame", "origin", "mm"])), h("dt", null, "origin error bar"), h("dd", null, B.cell(["interfaces", k, "frame", "origin", "bar"])),
        h("dt", null, "axes"), h("dd", null, (B.get(["interfaces", k, "frame", "axes"]) || []).map((_, i) => h("div", null, B.cell(["interfaces", k, "frame", "axes", i]))))),
      h("h4", null, "sections"), B.table(["interfaces", k, "sections"], (B.props(["$defs", "section_row"]) || []).filter((c) => c !== "rays"))))));
    const wcols = B.props(["$defs", "wrench"]);
    add(root, dvSection("Governing loads per interface", h("p", { class: "small muted" }, "Each row is the wrench at the condition where its component governs, in the interface frame."),
      ...keys(["interfaces"]).map((k) => h("div", { class: "dvsub" }, h("h3", { class: "dk" }, k), B.table(["interfaces", k, "wrenches"], wcols)))));
    const fall = B.get(["load_cases", "fall"]) || [];
    add(root, dvSection("Fall cases", ...fall.map((f, i) => {
      const t = ["load_cases", "fall", i], fam = (toks) => B.get(toks.concat(["direction_family"])) ? h("div", { class: "dvsub" }, h("h4", null, "direction family (the governing row marked)"),
        B.gen(toks.concat(["direction_family"]))) : null;
      return h("div", { class: "dvsub" }, h("h3", null, B.v(t.concat(["case"]))), B.gen(t, ["case", "wrenches", "direction_family"]), fam(t),
        ...Object.keys(f.wrenches || {}).map((w) => h("div", { class: "dvsub" }, h("h4", null, "at ", h("span", { class: "dk" }, w)), B.gen(t.concat(["wrenches", w]), ["direction_family"]), fam(t.concat(["wrenches", w])))));
    })));
    add(root, dvSection("Range of motion", B.gen(["rom"])));
    add(root, dvSection("Volume", B.gen(["volume"], ["stations"]), h("h3", null, "stations"), stationTable(B)));
    const st = B.get(["load_cases", "static"]) || [];
    const ifaces = [...new Set(st.map((r) => r.interface))];
    add(root, dvSection("Static sweep: hinge torque against joint angle", h("p", { class: "small muted" }, "The moment about the interface frame's z axis (lateral, the flexion axis of the ISB frame), maximised over the gravity sphere at each angle; one line per row."),
      ...ifaces.map((itf) => h("div", { class: "dvsub" }, h("h3", { class: "dk" }, itf), lineChart(B, st.map((r, i) => r.interface !== itf ? null : { label: h("span", null, B.v(["load_cases", "static", i, "payload"]), " ", B.v(["load_cases", "static", i, "payload_kg"]), " kg"),
        xs: ["load_cases", "static", i, "angles_deg"], ys: (j) => ["load_cases", "static", i, "max_moment_nm", j, 2] }).filter(Boolean), "joint angle (deg)", "moment about z (N m)")))));
    add(root, dvSection("Swing loads", B.table(["load_cases", "inertial"], B.props(["$defs", "inertial_row"]))));
    if ((B.get(["open"]) || []).length) add(root, dvSection("Open items", B.table(["open"], B.props(["$defs", "open_item"]))));
    return root;
  }
  function stationTable(B) { // the volume's stations: station and y, then every value the schema's section row names
    const rows = B.get(["volume", "stations"]) || [];
    const vkeys = [...new Set(rows.flatMap((r) => Object.keys(r.values || {})))];
    return h("div", { class: "tw" }, h("table", { class: "grid dvt" }, h("thead", null, h("tr", null, ["station_mm", "y_mm", ...vkeys].map((k) => h("th", { class: "dk" }, k)))),
      h("tbody", null, rows.map((_, i) => h("tr", null, h("td", null, B.cell(["volume", "stations", i, "station_mm"])), h("td", null, B.cell(["volume", "stations", i, "y_mm"])),
        vkeys.map((k) => h("td", null, B.cell(["volume", "stations", i, "values", k]))))))));
  }

  function sidecarView(path, data, schema) {
    const B = binder(path, data, schema), root = h("div", { class: "dataview", "data-schema": "cad-sidecar/1" });
    const pcols = B.props(["$defs", "parameter"]) || ["name", "class", "expression", "value", "unit", "address", "address_hash"];
    const params = B.get(["parameters"]) || [];
    add(root, B.gen([], ["parameters", "mass_properties", "exports", "drift", "timeline", "consumes", "generated_by", "inputs"]));
    add(root, dvSection("Parameters", h("p", { class: "small muted" }, "Classes by prefix (CONVENTIONS, CAD terms): in_ inherited from a thread address, dv_ design, dr_ derived."),
      h("div", { class: "tw" }, h("table", { class: "grid dvt" }, h("thead", null, h("tr", null, pcols.map((c) => h("th", { class: "dk" }, c)))),
        h("tbody", null, params.map((p, i) => h("tr", { class: "pclass c-" + p.class }, pcols.map((c) => h("td", null, B.cell(["parameters", i, c]))))))))));
    add(root, dvSection("Mass properties", B.gen(["mass_properties"])), dvSection("Exports", B.gen(["exports"])),
      dvSection("Drift", (B.get(["drift"]) || []).length ? B.gen(["drift"]) : h("p", { class: "empty" }, "None: every inherited parameter matches its address.")),
      dvSection("Timeline health", B.gen(["timeline"])));
    return root;
  }

  function runView(path, data, schema) {
    const B = binder(path, data, schema), root = h("div", { class: "dataview", "data-schema": "run-summary/1" });
    const jschema = schema && schema.properties && schema.properties.joints && schema.properties.joints.additionalProperties;
    const jcols = jschema && jschema.properties ? Object.keys(jschema.properties) : null;
    const joints = Object.keys(B.get(["joints"]) || {});
    add(root, B.gen([], ["joints", "contacts", "balance", "checks", "diagnostics", "env"]));
    add(root, dvSection("Joints", h("p", { class: "small muted" }, "Over the measurement window; ROM used against the limit, both in degrees."),
      h("div", { class: "tw" }, h("table", { class: "grid dvt" }, h("thead", null, h("tr", null, ["joint", ...(jcols || [])].map((c) => h("th", { class: "dk" }, c)))),
        h("tbody", null, joints.map((j) => h("tr", null, h("td", { class: "mono dk" }, j), (jcols || []).map((c) => h("td", null, B.cell(["joints", j, c]))))))))));
    add(root, dvSection("Contacts", B.gen(["contacts"])), dvSection("Balance", B.gen(["balance"])), dvSection("Checks", B.gen(["checks"])),
      dvSection("Diagnostics", B.gen(["diagnostics"])), dvSection("Environment", B.gen(["env"])));
    return root;
  }
  const DATA_VIEWS = { "segment-characterization/1": charView, "cad-sidecar/1": sidecarView, "run-summary/1": runView };

  async function schemaOf(path) {
    if (!FILES.schemas.has(path)) FILES.schemas.set(path, api("/api/ui/file?path=" + encodeURIComponent(path)).then((r) => { try { return JSON.parse(r.body.content); } catch (e) { return null; } }));
    return FILES.schemas.get(path);
  }

  function kvOf(obj) {
    const dl = h("dl", { class: "kv" });
    for (const [k, v] of Object.entries(obj || {})) add(dl, h("dt", null, k), h("dd", null, typeof v === "string" ? linkText(v) : linkText(JSON.stringify(v))));
    return dl;
  }

  function scalarEl(v) {
    if (v === null) return h("span", { class: "jv z" }, "null");
    if (typeof v === "string") return h("span", { class: "jv s" }, h("span", { class: "muted" }, "\""), linkText(v), h("span", { class: "muted" }, "\""));
    if (typeof v === "number") return h("span", { class: "jv n" }, String(v));
    return h("span", { class: "jv b" }, String(v));
  }
  /** A collapsible tree of a parsed JSON or YAML value; children are built when first opened. */
  function jsonTree(value, path, schema, at) {
    const target = at ? (L.addressParts("x#" + at) || { tokens: null }).tokens : null;
    const onPath = (tokens) => target && tokens.length <= target.length && tokens.every((t, i) => t === target[i]);
    const node = (key, v, tokens, depth) => {
      const ptr = L.pointerOf(tokens);
      const address = path + "#" + ptr;
      const li = h("li", { "data-ptr": ptr, class: target && tokens.length === target.length && onPath(tokens) ? "hl" : null });
      const desc = schema && tokens.length ? L.schemaDescription(schema, tokens) : null;
      const keyEl = key === null ? null : h("span", { class: "jk", title: ptr + (desc ? "\n" + desc : "") + "\nclick to copy " + address, onclick: (ev) => { ev.preventDefault(); copyText(address); } }, key, ": ");
      if (v !== null && typeof v === "object") {
        const arr = Array.isArray(v), n = arr ? v.length : Object.keys(v).length;
        const det = h("details");
        add(det, h("summary", { class: "jrow" }, keyEl, h("span", { class: "jsum" }, arr ? "[" + n + "]" : "{" + n + "}")));
        let built = false;
        const build = () => {
          if (built) return;
          built = true;
          const ul = h("ul");
          const entries = arr ? v.map((x, i) => [String(i), x]) : Object.entries(v);
          let shown = arr ? ARRAY_SHOWN : entries.length;
          if (arr && target && onPath(tokens) && target.length > tokens.length) shown = Math.max(shown, +target[tokens.length] + 1);
          const put = (from, to) => { for (const [k, x] of entries.slice(from, to)) ul.append(node(k, x, tokens.concat([k]), depth + 1)); };
          put(0, shown);
          if (entries.length > shown) {
            const more = h("li", null, h("button", { class: "more", type: "button", onclick: (ev) => { ev.currentTarget.parentNode.remove(); put(shown, entries.length); } }, "and " + (entries.length - shown) + " more"));
            ul.append(more);
          }
          det.append(ul);
        };
        det.addEventListener("toggle", () => { if (det.open) build(); });
        if (depth < 1 || onPath(tokens)) { det.open = true; build(); }
        li.append(det);
      } else li.append(h("div", { class: "jrow" }, keyEl, scalarEl(v)));
      return li;
    };
    return h("div", { class: "jtree" }, h("ul", null, node(null, value, [], 0)));
  }

  function csvView(t, path, at) {
    const target = at ? (L.addressParts("x#" + at) || { tokens: [] }).tokens : [];
    const wrap = h("div");
    if (t.error) add(wrap, banner("As an address source this CSV does not parse: " + t.error));
    add(wrap, h("div", { class: "small muted", style: "margin-bottom:6px" }, "CONVENTIONS section 3: the first column is the key, # lines are skipped. Click a cell to copy its address."));
    const table = h("table", { class: "csv" }, h("tr", null, t.header.map((c) => h("th", null, c))));
    for (const row of t.rows) {
      const tr = h("tr");
      row.forEach((cell, i) => {
        const a = path + "#" + L.pointerOf(i === 0 ? [row[0]] : [row[0], t.header[i]]);
        const hit = target.length && row[0] === target[0] && (target.length === 1 ? i === 0 : t.header[i] === target[1]);
        tr.append(h("td", { class: (i === 0 ? "key" : "") + (hit ? " hl" : ""), title: a, onclick: () => copyText(a) }, cell));
      });
      table.append(tr);
    }
    add(wrap, h("div", { style: "overflow:auto;max-height:75vh" }, table));
    if (target.length) setTimeout(() => { const el = wrap.querySelector("td.hl"); if (el) el.scrollIntoView({ block: "center", inline: "center" }); else toast("No cell at " + at, true); }, 0);
    return wrap;
  }

  function linesView(text) {
    const pre = h("div", { class: "lines" });
    const lines = String(text).split("\n");
    if (lines.length && lines[lines.length - 1] === "") lines.pop();
    lines.forEach((ln, i) => { pre.append(h("span", { class: "ln" }, String(i + 1)), ln, "\n"); });
    return pre;
  }

  function stlPanel(s) {
    if (s.error) return banner("Not a readable STL: " + s.error);
    const f = (v) => v.map((x) => x.toFixed(3)).join(", ");
    return h("dl", { class: "kv" }, h("dt", null, "triangles"), h("dd", null, String(s.triangles)), h("dt", null, "vertices"), h("dd", null, String(s.vertices)),
      h("dt", null, "bounds"), h("dd", { class: "mono" }, s.bounds_min ? "[" + f(s.bounds_min) + "] to [" + f(s.bounds_max) + "]" : "empty"),
      h("dt", null, "units"), h("dd", null, s.units), h("dt", null, "on the body"), h("dd", { class: "muted" }, "the body page arrives with Part C"));
  }

  function consumesPanel(c) {
    const det = h("details", { class: "front consumes" });
    if (c.moved || c.unresolved) det.open = true;
    const sum = c.whole ? (c.whole.state === "unchanged" ? "inputs unchanged since written" : "inputs moved since written") : c.moved + " moved since written, " + (c.rows.length - c.moved - c.unresolved) + " unchanged";
    add(det, h("summary", null, h("b", null, "Consumes " + c.rows.length + " addresses: "), sum, c.unresolved ? ", " + c.unresolved + " do not resolve" : ""));
    if (c.whole) add(det, h("p", { class: "small" }, "Each address is listed without a hash, so only the whole is compared: ", c.whole.rule, ". Written ", h("span", { class: "mono" }, c.whole.written), ", now ", h("span", { class: "mono" }, c.whole.current), "."));
    const t = h("table", { class: "grid" }, h("tr", null, h("th", null, "address"), h("th", null, "written"), h("th", null, "now"), h("th", null, "")));
    for (const row of c.rows) add(t, h("tr", null, h("td", null, refEl({ t: "addr", s: row.address, address: row.address })), h("td", { class: "mono small" }, row.written || "–"),
      h("td", { class: "mono small" }, row.current || "–"), h("td", { class: "small " + (row.state === "unchanged" ? "same" : row.state === "no hash recorded" ? "" : "moved") }, row.state)));
    return add(det, t);
  }

  async function fileSide(side, r, d) {
    const actions = h("section", null, h("h2", { class: "sec" }, "Actions"),
      h("div", { style: "display:flex;flex-wrap:wrap;gap:6px" },
        h("button", { type: "button", onclick: () => openInEditor(r.path) }, "Open in editor"),
        h("a", { href: L.routeFormat({ name: "lineage", path: r.path }) }, "Lineage")));
    const mentions = h("section", null, h("h2", { class: "sec" }, "Mentioned in"),
      d.mentions && d.mentions.length ? h("ul", null, d.mentions.map((m) => h("li", null, h("a", { href: L.routeFormat({ name: "files", path: m.path }), "data-peek": m.path, class: "mono" }, m.path + ":" + m.line), h("div", { class: "muted" }, m.text))))
        : h("p", { class: "empty" }, "No other tracked file names this path."));
    const hist = h("section", null, h("h2", { class: "sec" }, "History"), h("p", { class: "empty" }, "loading"));
    add(side, actions, d.kind ? kindSection(d) : null, hist, mentions);
    const res = await api("/api/ui/history?path=" + encodeURIComponent(r.path));
    const cs = (res.body && res.body.commits) || [];
    hist.replaceChildren(h("h2", { class: "sec" }, "History"), cs.length ? h("ul", null, cs.map((c) => h("li", null, h("span", { class: "mono small" }, c.hash), " ", h("span", { class: "muted small" }, c.date.slice(0, 10)), h("div", null, linkText(c.subject)))))
      : h("p", { class: "empty" }, "No commits touch this path."));
  }
  async function openInEditor(path) {
    const r = await api("/api/ui/open?path=" + encodeURIComponent(path), { method: "POST", headers: { "X-Roadmap-Token": TOKEN } });
    if (r.ok) toast("Opened " + path + " in the editor"); else toast("Could not open the editor: " + ((r.body && r.body.error) || r.status), true);
  }
  /* ---------------------------------------------------------------- Search (T6) */
  const GROUP_NAMES = [["", "All"], ["id", "Ids"], ["nodes", "Nodes"], ["records", "Records"], ["decisions", "Decisions"], ["memos", "Memos"], ["briefs", "Briefs"], ["schemas", "Schemas"], ["paths", "Paths"], ["text", "Text"]];
  function marked_(text, words) { // the query's words marked in a snippet, built as nodes
    const frag = document.createDocumentFragment();
    const lower = text.toLowerCase();
    let at = 0;
    while (at < text.length) {
      let best = -1, len = 0;
      for (const w of words) { const i = lower.indexOf(w, at); if (i >= 0 && (best < 0 || i < best)) { best = i; len = w.length; } }
      if (best < 0) { frag.append(text.slice(at)); break; }
      frag.append(text.slice(at, best), h("mark", null, text.slice(best, best + len)));
      at = best + len;
    }
    return frag;
  }
  VIEWS.search = async (main, r, live) => {
    const input = h("input", { type: "search", value: r.q || "", "aria-label": "Search", placeholder: "an id, a title, a path or words" });
    const dirSel = h("select", { "aria-label": "Directory" }, h("option", { value: "" }, "every directory"),
      [...new Set((S.index ? S.index.files : []).filter((f) => f.path.includes("/")).map((f) => f.path.split("/")[0]))].sort().map((d) => h("option", { value: d, selected: d === r.dir ? "" : null }, d + "/")));
    const filters = h("span", { class: "filters" }, GROUP_NAMES.map(([g, label]) => h("button", { type: "button", "aria-pressed": (r.group || "") === g ? "true" : "false",
      onclick: () => { location.hash = L.routeFormat({ name: "search", q: input.value, group: g || undefined, dir: dirSel.value || undefined }); } }, label)));
    const results = h("div", { class: "results" });
    const page = section("sec-search", h("div", { class: "bar" }, input, dirSel), h("div", { class: "bar" }, filters), results);
    add(main, page);
    let timer = null;
    const run = async (q, group, dir) => {
      const res = await api("/api/ui/search?q=" + encodeURIComponent(q) + (group ? "&group=" + group : "") + (dir ? "&dir=" + encodeURIComponent(dir) : ""));
      if (!live() || input.value !== q) return;
      const d = res.body || { groups: [] };
      const words = q.toLowerCase().split(/\s+/).filter(Boolean);
      results.replaceChildren();
      if (!q) { add(results, h("p", { class: "empty" }, "Type an id, a title, a path or words. Ids come first.")); return; }
      if (!d.groups || !d.groups.length) { add(results, h("p", { class: "empty" }, "Nothing matches " + q + ".")); return; }
      for (const g of d.groups) {
        const box = h("div", { class: "group" }, h("h2", null, g.label + " ", h("span", { class: "muted" }, g.total > g.results.length ? g.results.length + " of " + g.total : String(g.total))));
        for (const it of g.results) {
          const hit = h("div", { class: "hit" });
          const link = h("a", { class: "t", href: it.href, "data-peek": it.id }, it.kind === "path" || it.kind === "text" ? it.id : it.id);
          add(hit, link, " ", it.status ? statusPill(it.status) : null, it.file_kind ? [" ", kindBadge(it.file_kind)] : null,
            it.title && it.title !== it.id ? h("div", null, marked_(it.title, words)) : null);
          for (const ln of it.lines || []) add(hit, h("div", { class: "snip" }, h("a", { href: it.href, class: "muted" }, ":" + ln.line + " "), marked_(ln.text, words)));
          box.append(hit);
        }
        results.append(box);
      }
    };
    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => { history.replaceState(null, "", L.routeFormat({ name: "search", q: input.value, group: r.group, dir: dirSel.value || undefined })); $("q").value = input.value; run(input.value, r.group, dirSel.value); }, 180);
    });
    input.addEventListener("keydown", (ev) => { if (ev.key === "Enter") { const a = results.querySelector(".hit a.t"); if (a) location.href = a.getAttribute("href"); } });
    dirSel.addEventListener("change", () => { location.hash = L.routeFormat({ name: "search", q: input.value, group: r.group, dir: dirSel.value || undefined }); });
    await run(r.q || "", r.group, r.dir);
    input.focus();
  };

  async function render() {
    const seq = ++S.renderSeq;
    const r = L.routeParse(location.hash);
    S.route = r;
    hidePeek();
    const sec = L.sectionOf(r);
    for (const a of document.querySelectorAll("#nav a")) { if (a.dataset.sec === sec) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); }
    for (const a of document.querySelectorAll("#panes a")) { if (a.dataset.pane === sec) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); }
    const tm = $("toolsmenu"); if (tm) { tm.open = false; tm.classList.toggle("cur", sec === "tools"); }
    if (r.name === "search") $("q").value = r.q || "";
    const main = $("main");
    const fresh = document.createElement("div");
    fresh.style.height = "100%";
    main.replaceChildren(fresh);
    try {
      await (VIEWS[r.name] || VIEWS.notfound)(fresh, r, () => seq === S.renderSeq);
    } catch (e) {
      if (seq === S.renderSeq) add(fresh, banner("This page failed: " + e.message));
    }
    if (S.firstPaintMs === null) { S.firstPaintMs = Math.round(performance.now()); document.documentElement.dataset.firstPaint = String(S.firstPaintMs); }
  }

  function connect() {
    if (typeof EventSource !== "function") return;
    if (new URLSearchParams(location.search).get("nolive") === "1") { setLive("off"); $("live").querySelector("span").textContent = "not following (capture)"; return; } // a headless capture never idles with a stream open
    const es = new EventSource("/api/ui/events");
    es.onopen = () => { if (S.serverGone) { S.serverGone = false; setBanners(); } setLive("on"); };
    es.onerror = () => { setLive("off"); };
    es.addEventListener("repo-changed", async () => {
      S.peeks.clear();
      FILES.recent = null;
      FILES.schemas.clear();
      await loadIndex();
      if (!typing(document.activeElement)) render();
    });
    es.addEventListener("thread-changed", () => { S.peeks.clear(); loadRework(); });
  }

  const UI = { h, add, linkify, linkText, mdEl, refEl, copyButton, statusPill, kindBadge, setKnown: (k) => { S.known = k; } };
  if (window.FREYJA_TEST) { window.FreyjaUI = UI; return; }

  async function boot() {
    applyTheme(pref("theme") || "system");
    $("theme").addEventListener("click", cycleTheme);
    $("help").addEventListener("click", () => { $("keys").hidden = !$("keys").hidden; });
    $("keys").addEventListener("click", (ev) => { if (ev.target === $("keys")) $("keys").hidden = true; });
    $("q").addEventListener("keydown", (ev) => { if (ev.key === "Enter") location.hash = L.routeFormat({ name: "search", q: $("q").value }); });
    document.addEventListener("keydown", onKey);
    $("dockopen").addEventListener("click", () => { $("toolsmenu").open = false; openDock(true); });
    if (pref("dock") === "1") openDock(true);
    if (DESKTOP && window.FreyjaClaude) window.FreyjaClaude.start(); // the session starts with the window, so the tab is ready on first visit
    tabTitles();
    wirePeeks();
    window.addEventListener("hashchange", render);
    await loadIndex();
    await render();
    loadRework();
    connect();
  }
  boot();
})();
