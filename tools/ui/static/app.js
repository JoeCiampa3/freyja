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
    const [res, pinsRes] = await Promise.all([api("/api/ui/home"), api("/api/pins")]);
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

    add(grid, h("div", { class: "col" }, p1, p3), h("div", { class: "col" }, p2, p4)); // two columns, each its own stack: a long panel never leaves a gap beside it
  };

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
        h("span", { class: "muted small", title: "Part B of the brief" }, "Lineage: with Part B")));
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
