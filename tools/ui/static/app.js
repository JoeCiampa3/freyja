/*
 * The app's interface (docs/briefs/architecture/thread-viewer-brief1.md). No build step, no framework: marked for Markdown (served from
 * tools/roadmap/viewer/), FreyjaLogic (logic.js) for everything pure. It reads the /api/ui/ routes; its one write-shaped call is
 * POST /api/ui/open (asks the editor to open a tracked file). HTML is built from data only through FreyjaLogic.renderMarkdown, assigned at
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
  function kindBadge(kind, banner) {
    return h("span", { class: "kind " + kind, title: kind === "generated" ? "generated" + (banner && banner.tool ? " by " + banner.tool : "") + ": never edit by hand" : kind === "authored" ? "authored: CONVENTIONS section 2 marks this directory authored" : "unmarked: no banner, and no CONVENTIONS row marks the directory authored" }, kind);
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
    add(b, S.problems.map((p) => banner(p)), S.serverGone ? banner("The server stopped answering. Start it again with python tools/fy ui; this page reconnects on its own.") : null);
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
        h("div", { class: "pk-foot" }, d.found ? "Click to open" : "Nothing in the repo has this name"));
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
  const THEMES = ["system", "light", "dark"];
  function applyTheme(t) {
    const q = new URLSearchParams(location.search).get("theme"); // for captures
    const v = q === "light" || q === "dark" ? q : t;
    if (v === "light" || v === "dark") document.documentElement.dataset.theme = v; else delete document.documentElement.dataset.theme;
    $("theme").textContent = v === "light" ? "☀" : v === "dark" ? "☾" : "◐";
    $("theme").title = "Theme: " + (v === "light" || v === "dark" ? v : "follows the system") + " (click to change)";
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
  const GO = { h: "#/home", t: "#/thread", b: "#/body", l: "#/library/decisions", f: "#/files" };
  function onKey(ev) {
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
    if (ev.key === "Escape") {
      hidePeek();
      $("keys").hidden = true;
      if (typing(ev.target)) ev.target.blur();
      return;
    }
    if (typing(ev.target)) return;
    if (ev.key === "/") { ev.preventDefault(); $("q").focus(); $("q").select(); return; }
    if (ev.key === "?") { $("keys").hidden = !$("keys").hidden; return; }
    if (ev.key === "g") { S.gAt = Date.now(); return; }
    if (Date.now() - S.gAt < 1500) {
      S.gAt = 0;
      if (ev.key === "r") { location.href = "/roadmap/"; return; }
      if (GO[ev.key]) { location.hash = GO[ev.key]; }
    }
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
      h("p", { class: "muted" }, "The impact page arrives with Part B. Until then, the command:"), cmd("python tools/fy thread impact " + r.address));
  };

  function later(title, part, what, links) {
    return (main) => add(main, section("sec-later", pageHead(title, part), h("p", null, what),
      links && links.length ? h("ul", null, links.map(([label, path]) => h("li", null, h("a", { href: L.routeFormat({ name: "files", path }) }, label)))) : null));
  }
  VIEWS.thread = later("Thread", "Part B of the brief", "The graph, the record pages, the stale trace and impact arrive with Part B. The generated thread is readable now:",
    [["thread/STATUS.md", "thread/STATUS.md"], ["the dossiers", "thread/dossiers"], ["the records", "thread/records"]]);
  VIEWS.record = (main, r) => { location.replace(L.routeFormat({ name: "files", path: "thread/dossiers/" + r.id + ".md" })); };
  VIEWS.why = VIEWS.thread; VIEWS.impact = VIEWS.thread; VIEWS.lineage = VIEWS.thread;
  VIEWS.body = later("Body", "Part C of the brief", "The body page (the skeleton at q = 0, the CAD parts in place, the interface frames) arrives with Part C.", [["the model's template", "sim/models/freyja_template.xml"]]);
  for (const n of ["decisions", "memos", "briefs", "schemas", "checks", "decision", "memo", "schema"])
    VIEWS[n] = later("Library", "Part C of the brief", "Decisions, memos, briefs, schemas and checks get their own pages with Part C. Their files are browsable now:",
      [["decisions", "decisions"], ["memos", "docs/memos"], ["briefs", "docs/briefs"], ["schemas", "docs/schemas"]]);
  VIEWS.home = later("Freyja", "", "The front door arrives with T7.", []);
  VIEWS.files = later("Files", "", "The file views arrive with T5.", []);
  VIEWS.search = later("Search", "", "Search arrives with T6.", []);

  async function render() {
    const seq = ++S.renderSeq;
    const r = L.routeParse(location.hash);
    S.route = r;
    hidePeek();
    const sec = L.sectionOf(r);
    for (const a of document.querySelectorAll("#nav a")) { if (a.dataset.sec === sec) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); }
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
      await loadIndex();
      if (!typing(document.activeElement)) render();
    });
    es.addEventListener("thread-changed", () => { S.peeks.clear(); });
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
    wirePeeks();
    window.addEventListener("hashchange", render);
    await loadIndex();
    await render();
    connect();
  }
  boot();
})();
