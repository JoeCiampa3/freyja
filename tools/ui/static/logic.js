/*
 * The app's pure logic (docs/briefs/architecture/thread-viewer-brief1.md): routing, the id linker and its grammar, the address grammar's display,
 * Markdown, tables of contents, relative links, tree shaping, statuses and small formatters. Nothing here touches the DOM; it is exposed as
 * window.FreyjaLogic so that tests/test_ui_logic.py and tests/test_ui_linker.py run it in a headless browser against values Python computes.
 *
 * The id grammar is tools/ui/ids.py's, under tools/roadmap/refs.token_re's rule: an id is a whole token bounded by characters outside
 * [a-z0-9_.-], and a full stop that ends a sentence does not extend it. A token ending in a file extension is a file name, not an id.
 */
"use strict";
(function () {
  const KINDS = [
    ["node", "rm\\.[a-z0-9-]+"],
    ["decision", "adr-[0-9]{4}"],
    ["record", "(?:seg|jnt|part|if|lc|hn|work)\\.[a-z0-9_.-]*[a-z0-9_-]"],
    ["check", "check\\.[a-z0-9_.-]*[a-z0-9_-]"],
    ["requirement", "req\\.[a-z0-9_.-]*[a-z0-9_-]"],
    ["run", "run\\.[0-9]{8}-[0-9]{4}-[a-z0-9_.-]*[a-z0-9_-]"],
    ["gait", "gait\\.[0-9]{8}-[0-9]{4}-[a-z0-9_.-]*[a-z0-9_-]"],
    ["memo", "memo[0-9]+[a-z]?"],
  ];
  const BEFORE = "(?<![a-z0-9_.-])", AFTER = "(?![a-z0-9_-])(?!\\.[a-z0-9_-])";
  const ID_SRC = BEFORE + "(?:" + KINDS.map((k) => k[1]).join("|") + ")" + AFTER;
  const FILE_EXT = /\.(?:md|ya?ml|json|csv|py|js|html|txt|stl|step|png|svg|xml|obj|npz|ini|cmd)$/;
  const KIND_RES = KINDS.map(([k, p]) => [k, new RegExp("^(?:" + p + ")$")]);

  function kindOf(token) {
    if (typeof token !== "string" || FILE_EXT.test(token)) return null;
    for (const [k, rx] of KIND_RES) if (rx.test(token)) return k;
    return null;
  }

  /** Every id-shaped token in a string: [{id, kind, start, end}] in order (tools/ui/ids.find). */
  function findIds(text) {
    const out = [], rx = new RegExp(ID_SRC, "g");
    let m;
    while ((m = rx.exec(String(text))) !== null) {
      if (FILE_EXT.test(m[0])) continue;
      out.push({ id: m[0], kind: kindOf(m[0]), start: m.index, end: m.index + m[0].length });
    }
    return out;
  }

  /* An address is <source>#<JSON pointer>: the source is `snapshot`, a record or requirement id, or a repo path to a JSON, YAML or CSV file
   * (CONVENTIONS section 3). In running text it is linked only with a pointer, and a trailing full stop, comma or bracket is not part of it. */
  const ADDR_SRC = "(?<![A-Za-z0-9_.\\/~-])((?:snapshot|[a-z]+\\.[a-z0-9_.-]*[a-z0-9_-]|(?:[A-Za-z0-9_.~-]+\\/)*[A-Za-z0-9_.~-]+\\.(?:json|ya?ml|csv)))#(\\/[^\\s`'\"<>|\\[\\]{},;]*)";
  const PATH_SRC = "(?<![A-Za-z0-9_.\\/~#-])(?:\\.\\/)?([A-Za-z0-9_.~-]+(?:\\/[A-Za-z0-9_.~-]*)*)";

  function trimTail(s) { // a sentence's full stop, colon or closing bracket after a token is not part of it
    let t = s;
    while (/[.,:;)\]]$/.test(t)) {
      if (t.endsWith(")") && (t.match(/\(/g) || []).length >= (t.match(/\)/g) || []).length) break;
      t = t.slice(0, -1);
    }
    return t;
  }

  /**
   * Split text into segments: {t: "text", s}, {t: "addr", s, address}, {t: "path", s, path, dir}, {t: "id", s, id, kind, found}.
   * Addresses win over paths, paths over ids. `known` is {ids: {id: kind}, paths: Set, dirs: Set}.
   */
  function findLinks(text, known) {
    text = String(text);
    const marks = []; // [start, end, segment]
    const free = (a, b) => marks.every(([s, e]) => b <= s || a >= e);
    const arx = new RegExp(ADDR_SRC, "g");
    let m;
    while ((m = arx.exec(text)) !== null) {
      const raw = trimTail(m[0]);
      if (!raw.includes("#/")) continue;
      marks.push([m.index, m.index + raw.length, { t: "addr", s: raw, address: raw }]);
      arx.lastIndex = m.index + raw.length;
    }
    const prx = new RegExp(PATH_SRC, "g");
    while ((m = prx.exec(text)) !== null) {
      if (!m[0]) { prx.lastIndex++; continue; }
      let raw = trimTail(m[0]);
      let start = m.index;
      if (raw.startsWith("./")) { raw = raw.slice(2); start += 2; }
      const p = raw.endsWith("/") ? raw.slice(0, -1) : raw;
      const isFile = known && known.paths && known.paths.has(p), isDir = known && known.dirs && known.dirs.has(p);
      if ((isFile || isDir) && (p.includes("/") || isFile || raw.endsWith("/")) && free(start, start + raw.length))
        marks.push([start, start + raw.length, { t: "path", s: raw, path: p, dir: !isFile }]);
    }
    for (const f of findIds(text)) {
      if (free(f.start, f.end)) marks.push([f.start, f.end, { t: "id", s: f.id, id: f.id, kind: f.kind, found: !!(known && known.ids && known.ids[f.id]) }]);
    }
    marks.sort((a, b) => a[0] - b[0]);
    const out = [];
    let at = 0;
    for (const [s, e, seg] of marks) {
      if (s < at) continue;
      if (s > at) out.push({ t: "text", s: text.slice(at, s) });
      out.push(seg);
      at = e;
    }
    if (at < text.length) out.push({ t: "text", s: text.slice(at) });
    return out;
  }

  /** The address's parts for display: source, pointer tokens (unescaped), and whether the source is a path. */
  function addressParts(a) {
    const m = /^([^#\s]+)#((?:\/[^\s]*)?)$/.exec(String(a));
    if (!m) return null;
    const tokens = m[2] === "" ? [] : m[2].slice(1).split("/").map((t) => t.replace(/~1/g, "/").replace(/~0/g, "~"));
    return { source: m[1], pointer: m[2], tokens, isPath: m[1].includes("/") || /\.(json|ya?ml|csv)$/.test(m[1]) };
  }
  function pointerOf(tokens) { return tokens.map((t) => "/" + String(t).replace(/~/g, "~0").replace(/\//g, "~1")).join(""); }

  /* ---------------------------------------------------------------- routing
   * Hash routes, so back and forward work and every view has a URL to paste. A path or an address is one encoded segment. */
  const enc = encodeURIComponent;
  function dec(s) { try { return decodeURIComponent(s); } catch (e) { return null; } }

  const LIB = { decisions: "decisions", memos: "memos", briefs: "briefs", schemas: "schemas", checks: "checks", catalog: "catalog", requirements: "requirements" };
  const LIB_ONE = { decision: "id", memo: "n", schema: "id" };

  function routeParse(hash) {
    let h = String(hash || "");
    if (h === "" || h === "#" || h === "#/") return { name: "home" };
    if (!h.startsWith("#/")) return { name: "notfound", hash: h };
    h = h.slice(2);
    const qi = h.indexOf("?");
    const path = qi < 0 ? h : h.slice(0, qi), q = new URLSearchParams(qi < 0 ? "" : h.slice(qi + 1));
    const seg = path.split("/");
    const head = seg[0], rest = path.slice(head.length + 1);
    const opt = (r, keys) => { for (const k of keys) if (q.get(k) !== null && q.get(k) !== "") r[k] = q.get(k); return r; };
    switch (head) {
      case "home": return seg.length === 1 ? { name: "home" } : { name: "notfound", hash };
      case "search": return opt({ name: "search", q: q.get("q") || "" }, ["group", "dir"]);
      case "files": {
        if (seg.length === 1 || rest === "") return { name: "files", path: "" };
        const p = dec(rest);
        return p === null ? { name: "notfound", hash } : opt({ name: "files", path: p }, ["at", "h", "view"]);
      }
      case "address": { const a = dec(rest); return a ? { name: "address", address: a } : { name: "notfound", hash }; }
      case "thread": {
        if (seg.length === 1) return opt({ name: "thread" }, ["view", "focus", "edge", "whatif"]);
        const id = dec(seg[1]);
        if (seg.length === 2) return opt({ name: "record", id }, ["h"]);
        if (seg.length === 3 && seg[2] === "why") return { name: "why", id };
        return { name: "notfound", hash };
      }
      case "impact": { const r = { name: "impact" }; if (q.get("a")) r.a = q.get("a"); const e = q.getAll("edit"); if (e.length) r.edits = e; return r; }
      case "lineage": { const p = dec(rest); return p ? { name: "lineage", path: p } : { name: "notfound", hash }; }
      case "body": return { name: "body" };
      case "tools": {
        if (seg.length === 1) return { name: "tools" };
        if (seg.length === 2 && /^[a-z0-9-]+$/.test(seg[1])) return { name: "tools", tool: seg[1] };
        return { name: "notfound", hash };
      }
      case "agents": { // agent team brief 2, T8: the list, one goal, or a file at a goal or audit branch
        if (seg.length === 1) return { name: "agents" };
        if (seg.length === 2 && seg[1] === "file") return opt({ name: "agents", file: true }, ["ref", "path"]);
        if (seg.length === 2 && /^dg-[0-9]{3}-[a-z0-9-]+$/.test(seg[1])) return { name: "agents", goal: seg[1] };
        return { name: "notfound", hash };
      }
      case "harmonia": { // body plans brief 1: the board, or one body plan, fit-out or split
        if (seg.length === 1) return { name: "harmonia" };
        if (seg.length === 2 && /^(bp|fo|sp)\.[a-z0-9._-]+$/.test(dec(seg[1]))) return { name: "harmonia", item: dec(seg[1]) };
        return { name: "notfound", hash };
      }
      case "cad": case "sim": case "claude": case "pickers": case "spine": { // workbench brief 1, T2: the workbench's panes; T8 and T9: one run or part; spine-model brief 1, T5
        if (seg.length === 1) return { name: head };
        const id = seg.length === 2 && (head === "sim" || head === "cad") ? dec(seg[1]) : null;
        return id ? { name: head, id } : { name: "notfound", hash };
      }
      case "library": {
        if (seg.length === 2 && LIB[seg[1]]) return seg[1] === "checks" ? opt({ name: "checks" }, ["h"]) : { name: LIB[seg[1]] };
        if (seg.length === 3 && LIB_ONE[seg[1]]) { const v = dec(seg[2]); const r = { name: seg[1] }; r[LIB_ONE[seg[1]]] = v; return seg[1] === "schema" ? r : opt(r, ["h"]); }
        return { name: "notfound", hash };
      }
      default: return { name: "notfound", hash };
    }
  }

  function routeFormat(r) {
    const qs = (pairs) => { const sp = new URLSearchParams(); for (const [k, v] of pairs) if (v !== undefined && v !== null && v !== "") sp.append(k, v); const s = sp.toString(); return s ? "?" + s : ""; };
    switch (r.name) {
      case "home": return "#/home";
      case "search": return "#/search" + qs([["q", r.q], ["group", r.group], ["dir", r.dir]]);
      case "files": return "#/files" + (r.path ? "/" + enc(r.path) : "") + qs([["at", r.at], ["h", r.h], ["view", r.view]]);
      case "address": return "#/address/" + enc(r.address);
      case "thread": return "#/thread" + qs([["view", r.view], ["focus", r.focus], ["edge", r.edge], ["whatif", r.whatif]]);
      case "record": return "#/thread/" + enc(r.id) + qs([["h", r.h]]);
      case "why": return "#/thread/" + enc(r.id) + "/why";
      case "impact": return "#/impact" + qs([["a", r.a], ...(r.edits || []).map((e) => ["edit", e])]);
      case "lineage": return "#/lineage/" + enc(r.path);
      case "body": return "#/body";
      case "tools": return "#/tools" + (r.tool ? "/" + r.tool : "");
      case "agents": return "#/agents" + (r.goal ? "/" + r.goal : r.file ? "/file" + qs([["ref", r.ref], ["path", r.path]]) : "");
      case "harmonia": return "#/harmonia" + (r.item ? "/" + enc(r.item) : "");
      case "cad": case "sim": case "claude": case "pickers": case "spine": return "#/" + r.name + (r.id ? "/" + enc(r.id) : "");
      case "decisions": case "memos": case "briefs": case "schemas": case "catalog": case "requirements": return "#/library/" + r.name;
      case "checks": return "#/library/checks" + qs([["h", r.h]]);
      case "decision": return "#/library/decision/" + enc(r.id) + qs([["h", r.h]]);
      case "memo": return "#/library/memo/" + enc(r.n) + qs([["h", r.h]]);
      case "schema": return "#/library/schema/" + enc(r.id);
      default: return r.hash || "#/home";
    }
  }

  /** The section a route belongs to, for the top bar. */
  function sectionOf(r) {
    return { home: "home", search: "search", files: "files", address: "files", lineage: "files", thread: "thread", record: "thread", why: "thread", impact: "thread",
      body: "body", tools: "tools", agents: "agents", harmonia: "harmonia", cad: "cad", sim: "sim", claude: "claude", pickers: "pickers", spine: "spine" }[r.name] || (["decisions", "memos", "briefs", "schemas", "checks", "catalog", "requirements", "decision", "memo", "schema"].includes(r.name) ? "library" : "");
  }

  /* ---------------------------------------------------------------- relative links and slugs */

  /** The repo path a relative link in the file at `base` points to, or null when it leaves the root. Fragments and queries are dropped. */
  function resolveRelative(base, href) {
    let h = String(href).split("#")[0].split("?")[0];
    if (h === "") return null;
    h = dec(h) === null ? h : dec(h);
    const parts = h.startsWith("/") ? [] : String(base).split("/").slice(0, -1);
    for (const p of h.replace(/^\/+/, "").split("/")) {
      if (p === "" || p === ".") continue;
      if (p === "..") { if (!parts.length) return null; parts.pop(); } else parts.push(p);
    }
    return parts.join("/");
  }

  /** GitHub-style heading slugs, numbered on repeats. */
  function slugger() {
    const seen = new Map();
    return (text) => {
      let s = String(text).toLowerCase().trim().replace(/<[^>]*>/g, "").replace(/[^\p{L}\p{N}\s_-]/gu, "").replace(/\s/g, "-");
      const n = seen.get(s) || 0;
      seen.set(s, n + 1);
      return n ? s + "-" + n : s;
    };
  }

  function esc(s) { return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }

  function splitFrontMatter(text) {
    const m = /^---[ \t]*\r?\n([\s\S]*?)^---[ \t]*$\r?\n?/m.exec(String(text));
    return m && m.index === 0 ? { front: m[1], body: String(text).slice(m[0].length) } : { front: null, body: String(text) };
  }

  /**
   * Markdown to HTML: raw HTML escaped, images reduced to their alt text unless they are tracked images, links rewritten: http(s) and mailto
   * stay external, a relative link becomes the app's page for the tracked file it names (or a marked broken link), an in-page #fragment
   * becomes this page's heading. Returns {html, toc: [{level, text, slug}], broken: [href]}.
   * opts: {base: the file's repo path, known: {paths, dirs}, self: (slug) => href of this page at a heading}.
   */
  function renderMarkdown(src, opts) {
    opts = opts || {};
    const known = opts.known || { paths: new Set(), dirs: new Set() };
    const slug = slugger(), toc = [], broken = [];
    const self = opts.self || ((s) => "#" + s);
    const pre = opts.prefix || ""; // "/" on a page whose own hash routes are not the app's (the roadmap page, T19): the app's routes open the app
    const md = new marked.Marked({ gfm: true, breaks: false });
    const target = (href) => {
      const h = String(href || "").trim();
      if (/^(https?:|mailto:)/i.test(h)) return { href: h, external: true };
      if (h.startsWith("#/")) return { href: pre + h };
      if (h.startsWith("#")) return { href: self(h.slice(1)) };
      if (/^[a-z][a-z0-9+.-]*:/i.test(h)) return null; // every other scheme (script, data, file, ...) is dropped
      const p = opts.base !== undefined ? resolveRelative(opts.base, h) : null;
      if (p !== null && (known.paths.has(p) || known.dirs.has(p.replace(/\/$/, "")))) {
        const frag = h.includes("#") ? h.split("#")[1] : "";
        return { href: pre + routeFormat({ name: "files", path: p.replace(/\/$/, ""), h: frag || undefined }), path: p };
      }
      broken.push(h);
      return null;
    };
    md.use({
      renderer: {
        html(text) { return esc(typeof text === "string" ? text : (text && text.text) || ""); },
        image(href, title, text) {
          const t = typeof href === "object" && href ? href : { href, title, text };
          const p = opts.base !== undefined && !/^[a-z][a-z0-9+.-]*:/i.test(t.href || "") ? resolveRelative(opts.base, t.href || "") : null;
          if (p && known.paths.has(p) && /\.(png|svg)$/i.test(p)) return '<img alt="' + esc(t.text || "") + '" src="/api/ui/file?path=' + enc(p) + '&amp;raw=1">';
          return esc(t.text || "");
        },
        link(href, title, text) {
          const t = typeof href === "object" && href ? href : { href, title, text };
          const to = target(t.href);
          if (to === null) return '<span class="broken" title="' + esc("not a tracked file: " + (t.href || "")) + '">' + t.text + "</span>";
          return '<a href="' + esc(to.href) + '"' + (to.external ? ' rel="noopener noreferrer" target="_blank" class="ext"' : "") + (to.path ? ' data-peek="' + esc(to.path) + '"' : "") + ">" + t.text + "</a>";
        },
        heading(text, level, raw) {
          const t = typeof text === "object" && text ? text : { text, depth: level, raw };
          const plain = String(t.raw !== undefined ? t.raw : t.text).replace(/[`*_]/g, "");
          const s = slug(plain);
          toc.push({ level: t.depth, text: plain, slug: s });
          const inner = typeof text === "object" ? this.parser.parseInline(t.tokens) : t.text;
          if (opts.anchors === false) return "<h" + t.depth + ">" + inner + "</h" + t.depth + ">\n"; // a page without heading routes (the roadmap's)
          return "<h" + t.depth + ' id="h-' + esc(s) + '">' + inner + '<a class="hanchor" href="' + esc(self(s)) + '" aria-label="Link to this heading">¶</a></h' + t.depth + ">\n";
        },
      },
    });
    return { html: md.parse(String(src || "")), toc, broken };
  }

  /** T19: the app's route for an id by its kind, for a page that links ids without the peek service (the roadmap page). A node's is the
   * roadmap page's; a kind with no page of its own opens a search, whose first result is its page (G-A9). */
  function idRoute(id, kind) {
    switch (kind) {
      case "node": return "/roadmap/#/node/" + enc(id);
      case "decision": return routeFormat({ name: "decision", id });
      case "memo": return routeFormat({ name: "memo", n: id.slice(4) });
      case "record": return routeFormat({ name: "record", id });
      case "check": return routeFormat({ name: "checks", h: id });
      default: return routeFormat({ name: "search", q: id });
    }
  }

  /* ---------------------------------------------------------------- statuses: a glyph and a word, never colour alone */
  const STATUS = {
    // roadmap (tools/roadmap/viewer/app.js uses the same glyphs)
    done: ["✓", "done", "done"], in_progress: ["◐", "in progress", "in_progress"], active: ["▶", "active", "active"], ready: ["○", "ready", "ready"],
    expandable: ["+", "expandable", "expandable"], blocked: ["✕", "blocked", "blocked"], not_started: ["·", "not started", "not_started"],
    unknown: ["?", "unknown", "unknown"], superseded: ["–", "superseded", "superseded"], stale: ["!", "stale", "stale"],
    // records and decisions
    proposed: ["◇", "proposed", "expandable"], accepted: ["✓", "accepted", "done"],
    // work items
    unstamped: ["∅", "unstamped", "not_started"], current: ["✓", "current", "done"], drifted: ["≈", "drifted", "blocked"], reverified: ["✓", "reverified", "done"],
    // checks and gates
    PASS: ["✓", "pass", "done"], FAIL: ["✕", "fail", "blocked"], WAIVED: ["~", "waived", "unknown"], pass: ["✓", "pass", "done"], fail: ["✕", "fail", "blocked"],
    awaiting: ["…", "awaiting", "not_started"],
    // a record's work status that is stale reads as rework
  };
  function statusInfo(s) {
    if (s === null || s === undefined || s === "") return null;
    const k = String(s);
    if (k.startsWith("superseded-by")) return { glyph: "–", label: k, cls: "superseded" };
    const v = STATUS[k];
    return v ? { glyph: v[0], label: v[1], cls: v[2] } : { glyph: "?", label: k, cls: "unknown" };
  }

  /* ---------------------------------------------------------------- the file tree */

  /** A nested tree from flat paths: {name, path, dirs: [...], files: [...], count, size}. Directories first, both sorted by name. */
  function treeOf(files) {
    const root = { name: "", path: "", dirs: new Map(), files: [], count: 0, size: 0 };
    for (const f of files) {
      const parts = f.path.split("/");
      let node = root;
      node.count++; node.size += f.size || 0;
      for (let i = 0; i < parts.length - 1; i++) {
        const p = parts.slice(0, i + 1).join("/");
        if (!node.dirs.has(parts[i])) node.dirs.set(parts[i], { name: parts[i], path: p, dirs: new Map(), files: [], count: 0, size: 0 });
        node = node.dirs.get(parts[i]);
        node.count++; node.size += f.size || 0;
      }
      node.files.push(f);
    }
    const fin = (n) => ({ name: n.name, path: n.path, count: n.count, size: n.size, dirs: [...n.dirs.values()].sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0)).map(fin),
      files: n.files.slice().sort((a, b) => (a.path < b.path ? -1 : a.path > b.path ? 1 : 0)) });
    return fin(root);
  }
  function subtree(tree, path) {
    if (!path) return tree;
    let node = tree;
    for (const part of path.split("/")) { node = node.dirs.find((d) => d.name === part); if (!node) return null; }
    return node;
  }

  /** The area a changed file belongs to on the home page. */
  const AREAS = [["thread/records/", "records"], ["thread/stamps/", "records"], ["roadmap/nodes/", "nodes"], ["decisions/", "decisions"], ["docs/memos/", "memos"],
    ["docs/briefs/", "briefs"], ["data/", "data"], ["cad/", "CAD"], ["tools/", "tools"], ["tests/", "tools"], ["checks/", "tools"], ["analysis/", "tools"]];
  function areaOf(path) {
    for (const [p, a] of AREAS) if (String(path).startsWith(p)) return a;
    return "other";
  }
  function groupByArea(paths) {
    const out = {};
    for (const p of paths) (out[areaOf(p)] = out[areaOf(p)] || []).push(p);
    return out;
  }

  /* ---------------------------------------------------------------- JSON Schema descriptions for the tree view */

  /** The `description` of the schema node that governs the value at `tokens`, following properties, items, $ref into $defs, and oneOf/anyOf/allOf. */
  function schemaDescription(schema, tokens) {
    if (!schema || typeof schema !== "object") return null;
    const deref = (s, depth) => {
      if (!s || typeof s !== "object" || depth > 20) return s;
      if (typeof s.$ref === "string" && s.$ref.startsWith("#/")) {
        let cur = schema;
        for (const t of s.$ref.slice(2).split("/")) cur = cur && cur[t.replace(/~1/g, "/").replace(/~0/g, "~")];
        return deref(cur, depth + 1);
      }
      return s;
    };
    let nodes = [deref(schema, 0)];
    for (const t of tokens) {
      const next = [];
      for (let s of nodes) {
        s = deref(s, 0);
        if (!s || typeof s !== "object") continue;
        for (const k of ["oneOf", "anyOf", "allOf"]) if (Array.isArray(s[k])) nodes.push(...s[k].map((x) => deref(x, 0)).filter((x) => !nodes.includes(x)));
        if (s.properties && s.properties[t]) next.push(deref(s.properties[t], 0));
        else if (s.patternProperties) for (const [p, v] of Object.entries(s.patternProperties)) { try { if (new RegExp(p, "u").test(t)) next.push(deref(v, 0)); } catch (e) { /* a pattern this engine rejects */ } }
        if (/^(0|[1-9][0-9]*)$/.test(t)) { if (s.items && typeof s.items === "object") next.push(deref(s.items, 0)); if (Array.isArray(s.prefixItems) && s.prefixItems[+t]) next.push(deref(s.prefixItems[+t], 0)); }
        if (!next.length && s.additionalProperties && typeof s.additionalProperties === "object") next.push(deref(s.additionalProperties, 0));
      }
      nodes = next;
      if (!nodes.length) return null;
    }
    for (let s of nodes) {
      s = deref(s, 0);
      if (s && typeof s.description === "string") return s.description;
      for (const k of ["oneOf", "anyOf", "allOf"]) if (s && Array.isArray(s[k])) for (const x of s[k]) { const d = deref(x, 0); if (d && typeof d.description === "string") return d.description; }
    }
    return null;
  }

  /**
   * T15: a JSON Schema as documentation. {rows, branches, closed}: rows are the properties in order, nested by depth, each with its path
   * (`a.b`, `c[].d`), type, required, constraints and description; a $ref is followed (a recursive one stops with a note); oneOf and anyOf
   * become a row's branches; allOf entries with if/then become branches labelled by their condition, the others merge into the parent.
   */
  function schemaTable(root) {
    const at = (ref) => {
      if (typeof ref !== "string" || !ref.startsWith("#/")) return null;
      let x = root;
      for (const t of ref.slice(2).split("/")) x = x && typeof x === "object" ? x[t.replace(/~1/g, "/").replace(/~0/g, "~")] : null;
      return x && typeof x === "object" ? x : null;
    };
    const deref = (s, stack) => {
      let ref = null;
      while (s && typeof s === "object" && typeof s.$ref === "string") {
        ref = s.$ref.replace(/^#\//, "");
        if (stack.includes(ref)) return { s: at(s.$ref) || {}, ref, recursive: true, stack };
        const rest = Object.assign({}, s);
        delete rest.$ref;
        s = Object.assign({}, at(s.$ref) || {}, rest);
        stack = stack.concat([ref]);
      }
      return { s: s && typeof s === "object" ? s : {}, ref, recursive: false, stack };
    };
    const shallow = (s) => { let n = 0; while (s && s.$ref && n++ < 20) s = at(s.$ref); return s || {}; };
    const typeOf = (s0) => {
      const s = shallow(s0);
      if (s.type) {
        const t = [].concat(s.type);
        if (t.length === 1 && t[0] === "array" && s.items && typeof s.items === "object") return "array of " + typeOf(s.items);
        return t.join(" or ");
      }
      if (s.const !== undefined) return s.const === null ? "null" : typeof s.const;
      if (Array.isArray(s.enum)) return "enum";
      if (s.oneOf) return "one of";
      if (s.anyOf) return "any of";
      if (s.properties) return "object";
      return "any";
    };
    const cons = (s) => {
      const out = [], n = (k) => typeof s[k] === "number";
      if (s.const !== undefined) out.push("= " + JSON.stringify(s.const));
      if (Array.isArray(s.enum)) out.push("one of " + s.enum.map((x) => typeof x === "string" ? x : JSON.stringify(x)).join(", "));
      if (typeof s.pattern === "string") out.push("pattern " + s.pattern);
      if (typeof s.format === "string") out.push("format " + s.format);
      if (n("minLength")) out.push("at least " + s.minLength + " character" + (s.minLength === 1 ? "" : "s"));
      if (n("maxLength")) out.push("at most " + s.maxLength + " characters");
      if (n("minimum")) out.push("≥ " + s.minimum);
      if (n("exclusiveMinimum")) out.push("> " + s.exclusiveMinimum);
      if (n("maximum")) out.push("≤ " + s.maximum);
      if (n("exclusiveMaximum")) out.push("< " + s.exclusiveMaximum);
      if (n("minItems")) out.push("at least " + s.minItems + " item" + (s.minItems === 1 ? "" : "s"));
      if (n("maxItems")) out.push("at most " + s.maxItems + " item" + (s.maxItems === 1 ? "" : "s"));
      if (s.uniqueItems === true) out.push("unique items");
      if (n("minProperties")) out.push("at least " + s.minProperties + " key" + (s.minProperties === 1 ? "" : "s"));
      if (s.propertyNames && typeof s.propertyNames.pattern === "string") out.push("keys match " + s.propertyNames.pattern);
      if (s.not) out.push("not " + JSON.stringify(s.not));
      if (Array.isArray(s.required) && s.required.length && !s.properties) out.push("requires " + s.required.join(", ")); // a branch that only requires keys
      return out;
    };
    const condLabel = (cond, i) => {
      const parts = [];
      for (const [k, v] of Object.entries((cond && cond.properties) || {})) {
        if (v && v.const !== undefined) parts.push(k + " = " + (typeof v.const === "string" ? v.const : JSON.stringify(v.const)));
        else if (v && Array.isArray(v.enum)) parts.push(k + " in " + v.enum.join(", "));
      }
      return parts.length ? "if " + parts.join(" and ") : "condition " + (i + 1);
    };
    const branchesOf = (s, depth, path, stack) => {
      const out = [];
      for (const key of ["oneOf", "anyOf"]) {
        if (!Array.isArray(s[key])) continue;
        s[key].forEach((b, i) => {
          const d = deref(b, stack);
          out.push({ label: d.s.title || (d.ref ? d.ref.split("/").pop() : "option " + (i + 1)), kind: key, type: typeOf(d.s), constraints: cons(d.s), description: d.s.description || "",
            rows: d.recursive ? [] : walk(d.s, depth, path, d.stack) });
        });
      }
      if (Array.isArray(s.allOf)) s.allOf.forEach((b, i) => {
        const d = deref(b, stack);
        if (d.s.if && d.s.then) {
          const t = deref(d.s.then, d.stack);
          out.push({ label: condLabel(d.s.if, i), kind: "if", type: typeOf(t.s), constraints: cons(t.s), description: t.s.description || "", rows: walk(t.s, depth, path, t.stack) });
          if (d.s.else) { const e = deref(d.s.else, d.stack); out.push({ label: "otherwise (" + condLabel(d.s.if, i) + ")", kind: "else", type: typeOf(e.s), constraints: cons(e.s), description: e.s.description || "", rows: walk(e.s, depth, path, e.stack) }); }
        }
      });
      if (s.if && s.then) {
        const t = deref(s.then, stack);
        out.push({ label: condLabel(s.if, 0), kind: "if", type: typeOf(t.s), constraints: cons(t.s), description: t.s.description || "", rows: walk(t.s, depth, path, t.stack) });
      }
      return out;
    };
    function walk(s, depth, prefix, stack) {
      const rows = [];
      const props = Object.assign({}, s.properties || {});
      const req = new Set(Array.isArray(s.required) ? s.required : []);
      if (Array.isArray(s.allOf)) for (const b of s.allOf) { const d = deref(b, stack); if (!d.s.if) { Object.assign(props, d.s.properties || {}); (d.s.required || []).forEach((k) => req.add(k)); } }
      for (const [k, v] of Object.entries(props)) {
        const d = deref(v, stack);
        const path = prefix ? prefix + "." + k : k;
        const row = { depth, name: k, path, type: typeOf(v), required: req.has(k), constraints: cons(d.s), description: (v && v.description) || d.s.description || "", ref: d.ref };
        rows.push(row);
        if (d.recursive) { row.note = "recursive: " + d.ref; continue; }
        rows.push(...children(d.s, depth + 1, path, d.stack));
        const br = branchesOf(d.s, depth + 1, path, d.stack);
        if (br.length) row.branches = br;
      }
      return rows;
    }
    function children(s, depth, path, stack) {
      const out = [];
      if (s.properties || (Array.isArray(s.allOf) && s.allOf.some((b) => deref(b, stack).s.properties))) out.push(...walk(s, depth, path, stack));
      if (s.items && typeof s.items === "object" && !Array.isArray(s.items)) {
        const d = deref(s.items, stack);
        if (d.recursive) out.push({ depth, name: "[]", path: path + "[]", type: typeOf(s.items), required: false, constraints: [], description: "", ref: d.ref, note: "recursive: " + d.ref });
        else { out.push(...children(d.s, depth, path + "[]", d.stack)); }
      }
      if (s.additionalProperties && typeof s.additionalProperties === "object") {
        const d = deref(s.additionalProperties, stack);
        if (!d.recursive && (d.s.properties || d.s.items)) out.push({ depth, name: "*", path: path + ".*", type: typeOf(s.additionalProperties), required: false, constraints: cons(d.s), description: d.s.description || "any other key", ref: d.ref },
          ...children(d.s, depth + 1, path + ".*", d.stack));
      }
      return out;
    }
    const top = deref(root, []);
    return { rows: walk(top.s, 0, "", top.stack), branches: branchesOf(top.s, 0, "", top.stack), closed: top.s.additionalProperties === false || top.s.unevaluatedProperties === false,
      title: root.title || "", description: root.description || "" };
  }

  /**
   * T18: an STL as triangles, binary or ASCII, by tools/envelope/registry.read_stl's rule: binary when the header's count fits the length
   * exactly, else every `vertex` line. {positions: Float64Array of x y z per corner, 9 per triangle, triangles, binary}. Units as the file
   * holds them (the canonical CAD meshes: mm in the model body frame).
   */
  function parseStl(buf) {
    const dv = new DataView(buf);
    if (buf.byteLength >= 84) {
      const n = dv.getUint32(80, true);
      if (84 + 50 * n === buf.byteLength) {
        const pos = new Float64Array(n * 9);
        for (let i = 0; i < n; i++) { const o = 84 + 50 * i + 12; for (let k = 0; k < 9; k++) pos[i * 9 + k] = dv.getFloat32(o + 4 * k, true); }
        return { positions: pos, triangles: n, binary: true };
      }
    }
    const bytes = new Uint8Array(buf);
    let text = "";
    for (let i = 0; i < bytes.length; i++) if (bytes[i] < 128) text += String.fromCharCode(bytes[i]); // ascii, ignoring the rest
    const pts = [];
    for (const line of text.split(/\r?\n|\r/)) {
      const t = line.trim();
      if (t.startsWith("vertex")) pts.push(...t.split(/\s+/).slice(1, 4).map(Number));
    }
    if (!pts.length || pts.length % 9) throw new Error("not a binary or ASCII STL");
    return { positions: Float64Array.from(pts), triangles: pts.length / 9, binary: false };
  }

  /* ---------------------------------------------------------------- formatters */
  function fmtBytes(n) {
    if (n === null || n === undefined) return "";
    if (n < 1024) return n + " B";
    if (n < 1024 * 1024) return (n / 1024).toFixed(n < 10240 ? 1 : 0) + " KB";
    return (n / 1024 / 1024).toFixed(1) + " MB";
  }
  function ago(iso, nowMs) {
    const t = Date.parse(iso);
    if (!Number.isFinite(t)) return "";
    const s = Math.max(0, Math.round(((nowMs === undefined ? Date.now() : nowMs) - t) / 1000));
    if (s < 90) return s + " s ago";
    if (s < 90 * 60) return Math.round(s / 60) + " min ago";
    if (s < 36 * 3600) return Math.round(s / 3600) + " h ago";
    return Math.round(s / 86400) + " d ago";
  }

  /* ---------------------------------------------------------------- the thread graph (T9a, the brief's Amendment 2)
   * The station table, the health rule ("light") and the two layouts, as pure functions of what the page fetches: graph.json, the status
   * document and /api/thread/scene, gathered by threadModel. The same inputs give the same output whatever order their lists come in.
   * Coordinates are world units (one pixel at zoom 1), y downward. */
  const RECORD_PREFIX = { "seg.": "segment", "jnt.": "joint", "part.": "part", "if.": "interface", "lc.": "load_case", "hn.": "harness_run", "work.": "work_item" };

  function byId(list) { const o = {}; for (const x of list || []) o[x.id] = x; return o; }
  function cmp(a, b) { return a < b ? -1 : a > b ? 1 : 0; }

  /** The edges in play: authored ones, and derived ones too when opts.derived. */
  function graphEdges(graph, opts) {
    opts = opts || {};
    const origin = {};
    for (const t of graph.edge_types || []) origin[t.name] = t.origin;
    return (graph.edges || []).filter((e) => opts.derived || origin[e.type] === "authored");
  }

  /** The authored relations a layout places a record by: {id: {housed_in, zone_in, contact_in, of, between: [], path: []}}. graph.json sorts
   * its edges, so a harness run's path is read from the scene, which keeps the record's order. */
  function relations(graph) {
    const out = {};
    for (const e of graph.edges || []) {
      const r = (out[e.from] = out[e.from] || { between: [], path: [] });
      if (e.type === "between" || e.type === "path") r[e.type].push(e.to);
      else if (["housed_in", "zone_in", "contact_in", "of"].includes(e.type) && (r[e.type] === undefined || e.to < r[e.type])) r[e.type] = e.to;
    }
    for (const r of Object.values(out)) { r.between.sort(cmp); r.path.sort(cmp); }
    return out;
  }

  /**
   * The segments as the model's body tree, from the joints' derived `parent_segments` and `child_segments`: a joint links its parent segment to
   * each child segment that is not also a parent; a joint whose hinges all sit in one segment (the toe) is inside it. Returns {roots, order
   * (segments and joints depth first, children by joint id), depth (a segment's; a joint's is its child's minus one half), up: {child:
   * [joint, parent]}, down: {parent: [[joint, child]]}, inner: {segment: [joints]}}.
   */
  function bodyTree(graph) {
    const nodes = byId(graph.nodes);
    const parents = {}, children = {};
    for (const e of graph.edges || []) {
      if (e.type === "parent_segments") (parents[e.from] = parents[e.from] || []).push(e.to);
      if (e.type === "child_segments") (children[e.from] = children[e.from] || []).push(e.to);
    }
    const up = {}, inner = {};
    for (const j of Object.keys(children).sort(cmp)) {
      const ps = (parents[j] || []).slice().sort(cmp);
      for (const c of children[j].slice().sort(cmp)) {
        const p = ps.find((x) => x !== c);
        if (p === undefined) { if (ps.includes(c)) (inner[c] = inner[c] || []).push(j); continue; }
        if (!up[c]) up[c] = [j, p];
      }
    }
    const segs = Object.keys(nodes).filter((i) => nodes[i].kind === "segment").sort(cmp);
    const down = {};
    for (const c of segs) if (up[c] && nodes[up[c][1]]) (down[up[c][1]] = down[up[c][1]] || []).push([up[c][0], c]);
    for (const k of Object.keys(down)) down[k].sort((a, b) => cmp(a[0], b[0]) || cmp(a[1], b[1]));
    const roots = segs.filter((s) => !up[s] || !nodes[up[s][1]]);
    const order = [], depth = {}, seen = new Set();
    const visit = (s, d) => {
      if (seen.has(s)) return;
      seen.add(s); order.push(s); depth[s] = d;
      for (const j of inner[s] || []) if (!seen.has(j)) { seen.add(j); order.push(j); depth[j] = d; }
      for (const [j, c] of down[s] || []) {
        if (seen.has(c)) continue;
        if (!seen.has(j)) { seen.add(j); order.push(j); depth[j] = d + 0.5; }
        visit(c, d + 1);
      }
    };
    roots.forEach((s) => visit(s, 0));
    for (const s of segs) if (!seen.has(s)) { roots.push(s); visit(s, 0); } // a cycle: start it at its smallest id
    for (const i of Object.keys(nodes).sort(cmp)) if (nodes[i].kind === "joint" && !seen.has(i)) { seen.add(i); order.push(i); depth[i] = null; }
    return { roots, order, depth, up, down, inner };
  }

  /** One hop from a record over the edges given, both ways: {nodes: [id, then up to cap - 1 neighbours sorted], more: [the rest], edges}. The
   * dossier's cap (tools/thread/render.MERMAID_CAP) counts the record itself. */
  function neighbourhood(graph, id, cap) {
    const es = (graph.edges || []).filter((e) => e.from === id || e.to === id);
    const others = [...new Set(es.map((e) => (e.from === id ? e.to : e.from)))].filter((x) => x !== id).sort(cmp);
    const shown = others.slice(0, Math.max(0, (cap || 25) - 1));
    const keep = new Set([id, ...shown]);
    return { nodes: [id, ...shown], more: others.slice(shown.length), edges: es.filter((e) => keep.has(e.from) && keep.has(e.to)) };
  }

  /** The source of an address (what precedes `#`), or of an edit line `address=value`. */
  function sourceOf(address) { const a = String(address), i = a.indexOf("#"); return i < 0 ? null : a.slice(0, i); }
  /** The record an address belongs to: the record itself, or the record whose derived file it points into (tools/thread/build._record_of_address). */
  function recordOfAddress(address) {
    const src = sourceOf(address);
    if (src === null) return null;
    const m = /^thread\/derived\/(.+)\.json$/.exec(src);
    if (m) return m[1];
    return !src.includes("/") && Object.keys(RECORD_PREFIX).some((p) => src.startsWith(p)) ? src : null;
  }
  /** How many of a work item's consumed addresses fall in each record, and in each source outside the records. */
  function lensCounts(consumes) {
    const records = {}, files = {};
    for (const a of consumes || []) {
      const rec = recordOfAddress(a);
      if (rec) records[rec] = (records[rec] || 0) + 1;
      else { const src = sourceOf(a); files[src] = (files[src] || 0) + 1; }
    }
    return { records, files };
  }

  /* ---- the stations of Ariadne's thread: the brief's table, one row per station, the record column then the address-source column */
  const STATIONS = ["sheet", "snapshot", "model", "envelope", "load cases", "characterization", "requirements", "CAD", "validation"];
  const under = (s, dirs) => dirs.some((d) => s.startsWith(d));
  const isRec = (s, kinds) => new RegExp("^(?:" + kinds.join("|") + ")\\.[^/]+$").test(s);
  const isDerived = (s, kinds) => new RegExp("^thread/derived/(?:" + kinds.join("|") + ")\\.[^/]+\\.json$").test(s);
  const STATION_TABLE = [
    { station: "sheet", records: () => false, sources: () => false },
    { station: "snapshot", records: () => false, sources: (s) => s === "snapshot" || s.startsWith("params/") },
    { station: "model", records: (id) => isRec(id, ["seg", "jnt"]),
      sources: (s) => s.startsWith("sim/models/") || s === "checks/joint_polarity.yaml" || isRec(s, ["seg", "jnt"]) || isDerived(s, ["seg", "jnt"]) },
    { station: "envelope", records: () => false, sources: (s) => under(s, ["data/envelope/", "data/shoulder/", "data/makehuman/", "data/ansur2/"]) },
    { station: "load cases", records: (id) => isRec(id, ["lc"]),
      sources: (s) => isRec(s, ["lc"]) || isDerived(s, ["lc"]) || under(s, ["data/falls/", "sim/runs/", "sim/gait/", "sim/benchmarks/"]) },
    { station: "characterization", records: (id, out) => out !== undefined && out.startsWith("data/characterization/"), sources: (s) => s.startsWith("data/characterization/") },
    { station: "requirements", records: (id) => isRec(id, ["req"]), sources: (s) => s.startsWith("requirements/") },
    { station: "CAD", records: (id, out) => isRec(id, ["part", "if", "hn"]) || (out !== undefined && out.startsWith("cad/")),
      sources: (s) => s.startsWith("cad/") || isRec(s, ["part", "if", "hn"]) },
    { station: "validation", records: (id, out) => out !== undefined && under(out, ["fea/", "bench/"]), sources: (s) => under(s, ["fea/", "bench/"]) },
  ];
  /** A source's station index, or null when the table does not place it. */
  function stationOfSource(src) {
    for (let i = 0; i < STATION_TABLE.length; i++) if (STATION_TABLE[i].sources(String(src))) return i;
    return null;
  }
  /** A record's station index, or null. A work item is placed by its `output`; with none, it takes the station of the record it is `of`.
   * recs: {id: {output, of}} (the scene's records). */
  function stationOfRecord(id, recs, seen) {
    const r = (recs && recs[id]) || {};
    const isWork = /^work\./.test(id);
    if (isWork && !r.output) {
      seen = seen || new Set([id]);
      if (!r.of || seen.has(r.of)) return null;
      seen.add(r.of);
      return stationOfRecord(r.of, recs, seen);
    }
    for (let i = 0; i < STATION_TABLE.length; i++) {
      const row = STATION_TABLE[i];
      if (isWork ? row.records(id, r.output) && /^(characterization|CAD|validation)$/.test(row.station) : row.records(id, undefined)) return i;
    }
    return null;
  }

  /* ---- light: the health rule */
  const LIGHTS = ["red", "amber", "violet", "blue"];
  const LIGHT_RANK = { red: 4, amber: 3, violet: 2, blue: 1 };
  const LIGHT_COLOUR = { blue: "#62b6ff", amber: "#ffb238", red: "#ff5a4f", violet: "#b59cff" };
  const LIGHT_WORD = { blue: "current", amber: "stale", red: "broken", violet: "proposed", null: "none" };
  const WORK_LIGHT = { current: ["blue", "✓"], reverified: ["blue", "✓"], stale: ["amber", "!"], drifted: ["amber", "≈"], unknown: ["red", "?"], unstamped: ["violet", "∅"] };
  const WORK_WHY = { current: "every input matches its stamp", reverified: "re-verified against its stamp", stale: "an input moved since its stamp",
    drifted: "a pinned input drifted", unknown: "an input no longer resolves", unstamped: "never stamped" };
  const rank = (l) => LIGHT_RANK[l] || 0;

  /**
   * Every record's light. m: threadModel's result; whatif: {status_changes: {work id: {from, to}}} or null. Returns {id: {light (or null),
   * reason (words), glyph (work items)}}. Precedence red, amber, violet, blue, none:
   * - a work item: blue for current or reverified, amber for stale or drifted, red for unknown, violet for unstamped;
   * - any other record: the worst light of the work items that are `of` it, `of` a part housed in it, or consume an address in it; then red
   *   when it is an unsourced load case that is consumed, a segment whose mass budget is OVER, or carries a validation error; then violet
   *   when it is proposed and nothing made it red or amber. An active record that no work touches has no light.
   */
  function lights(m, whatif) {
    const work = Object.assign({}, m.work);
    for (const [i, c] of Object.entries((whatif && whatif.status_changes) || {})) if (c && c.to) work[i] = c.to;
    const out = {};
    const touching = {}; // record -> work items that are of it, of a part housed in it, or consume an address in it
    const touch = (rec, w) => { (touching[rec] = touching[rec] || new Set()).add(w); };
    const housedIn = {};
    for (const e of m.edges) if (e.type === "housed_in") (housedIn[e.to] = housedIn[e.to] || []).push(e.from);
    for (const e of m.edges) {
      if (m.nodes[e.from] && m.nodes[e.from].kind === "work_item" && (e.type === "of" || e.type === "consumes")) {
        touch(e.to, e.from);
        if (e.type === "of") for (const [seg, parts] of Object.entries(housedIn)) if (parts.includes(e.to)) touch(seg, e.from);
      }
    }
    for (const id of Object.keys(m.nodes).sort(cmp)) {
      const n = m.nodes[id];
      if (n.kind === "work_item") {
        const s = work[id], wl = WORK_LIGHT[s];
        out[id] = wl ? { light: wl[0], glyph: wl[1], reason: `work ${s}: ${WORK_WHY[s]}` } : { light: null, glyph: "", reason: "no work status: the thread has errors" };
        continue;
      }
      let best = { light: null, reason: n.status === "active" ? "active, and no work touches it" : `${n.status}, and no work touches it` };
      for (const w of [...(touching[id] || [])].sort(cmp)) {
        const wl = WORK_LIGHT[work[w]];
        if (wl && rank(wl[0]) > rank(best.light)) best = { light: wl[0], reason: `${w} is ${work[w]}: ${WORK_WHY[work[w]]}` };
      }
      const red = [];
      if (m.unsourcedConsumed.has(id)) red.push("an unsourced load case that work consumes");
      if (m.over[id]) red.push(`its mass budget is OVER (${m.over[id]})`);
      if (m.errors[id]) red.push(`a validation error: ${m.errors[id][0]}`);
      if (red.length) best = { light: "red", reason: red.join("; ") };
      else if (n.status === "proposed" && rank(best.light) < rank("violet")) best = { light: "violet", reason: "proposed, not yet accepted" + (best.light ? `; ${best.reason}` : "") };
      out[id] = best;
    }
    return out;
  }

  /**
   * The thread view's stations and the stretches between them. A station holds the records the table places there and the consumed address
   * sources it places there; it is non-empty when it holds either (the sheet: when params/snapshot.meta.json exists). Its light is the worst
   * of its records'. Stretch i joins station i - 1 to station i: dark unless both are non-empty; red where it lies between the station of a
   * moved address's source and the station of an `unknown` work item consuming it; amber on the same rule for a stale or drifted item; else blue.
   * Returns {stations: [{name, records, sources, nonEmpty, light, reason}], stretches: [{from, to, state}], unplaced: {records, sources}}.
   */
  function threadState(m, lit, whatif) {
    const work = Object.assign({}, m.work);
    for (const [i, c] of Object.entries((whatif && whatif.status_changes) || {})) if (c && c.to) work[i] = c.to;
    const moved = Object.assign({}, m.moved);
    for (const [i, as] of Object.entries((whatif && whatif.moved) || {})) moved[i] = (moved[i] || []).concat(as);
    const stations = STATIONS.map((name) => ({ name, records: [], sources: [], nonEmpty: false, light: null, reason: "" }));
    const unplaced = { records: [], sources: [] };
    for (const id of Object.keys(m.nodes).sort(cmp)) {
      const s = stationOfRecord(id, m.recs);
      if (s === null) unplaced.records.push(id); else stations[s].records.push(id);
    }
    for (const src of Object.keys(m.sources).sort(cmp)) {
      const s = stationOfSource(src);
      if (s === null) unplaced.sources.push(src); else stations[s].sources.push(src);
    }
    stations.forEach((st, i) => {
      st.nonEmpty = i === 0 ? !!m.sheet : st.records.length > 0 || st.sources.length > 0;
      for (const id of st.records) if (rank(lit[id] && lit[id].light) > rank(st.light)) { st.light = lit[id].light; st.reason = `${id}: ${lit[id].reason}`; }
    });
    const mark = {};
    for (const w of Object.keys(moved).sort(cmp)) {
      const state = { stale: "amber", drifted: "amber", unknown: "red" }[work[w]];
      const sw = stationOfRecord(w, m.recs);
      if (!state || sw === null) continue;
      for (const a of moved[w]) {
        const sa = stationOfSource(sourceOf(a));
        if (sa === null) continue;
        for (let i = Math.min(sa, sw) + 1; i <= Math.max(sa, sw); i++) if (rank(state) > rank(mark[i])) mark[i] = state;
      }
    }
    const stretches = [];
    for (let i = 1; i < stations.length; i++) {
      const lit2 = stations[i - 1].nonEmpty && stations[i].nonEmpty;
      stretches.push({ from: i - 1, to: i, state: lit2 ? mark[i] || "blue" : "dark" });
    }
    return { stations, stretches, unplaced };
  }

  /**
   * What the page fetched, gathered once: graph.json, the status document and /api/thread/scene. derived: include derived edges in `shown`.
   */
  function threadModel(graph, status, scene, opts) {
    const nodes = byId(graph.nodes);
    const recs = (scene && scene.records) || {};
    const over = {}, target = {};
    const segs = (status && status.budgets && status.budgets.segments) || {}; // the mass budget's segments (status_doc's `budgets`)
    for (const [id, b] of Object.entries(segs)) {
      target[id] = b.target_kg;
      if (b.over) over[id] = `${b.claimed_kg} kg claimed of ${b.target_kg} kg`;
    }
    const unsourcedConsumed = new Set(((status && status.unsourced) || []).filter((u) => (u.consumers || []).length).map((u) => u.id));
    const errors = {};
    for (const p of (status && status.problems) || []) if (p.level === "error") for (const id of p.ids || []) (errors[id] = errors[id] || []).push(p.message);
    const moved = {};
    for (const r of (status && status.rework) || []) moved[r.id] = (r.moved || []).map((x) => x.address);
    const sources = {};
    for (const r of Object.values(recs)) for (const [s, n] of Object.entries(r.sources || {})) sources[s] = (sources[s] || 0) + n;
    return { graph, nodes, edges: graph.edges || [], shown: graphEdges(graph, opts), rel: relations(graph), recs, work: Object.assign({}, graph.work_statuses || {}),
      over, target, unsourcedConsumed, errors, moved, sources, sheet: !!(scene && scene.sheet) };
  }

  /* ---- the orrery: the body tree as spiral arms */
  const ORR = { air: 1.3, spine: 1.3, leg: 1.1, limb: 0.8, gap: 8, joint: 6, part: 7, work: 9, star: 5, tier: 6, twist: 0.2, midTwist: 0.07, fan: [-Math.PI / 2 - 0.42, -3 * Math.PI / 2 + 0.3], beltStart: Math.PI * 160 / 180, beltStep: Math.PI / 18 };
  /** A segment's medallion radius from its mass budget's target (kg), so the heavy trunk reads larger than the hand. */
  function segRadius(kg) { return kg > 0 ? Math.max(14, Math.min(28, 12 + 3.2 * Math.sqrt(kg))) : 18; }
  function meteorRadius(j) { return 4 + Math.min(8, (j || 0) / 140); }
  const moonR = (kind) => (kind === "work_item" ? ORR.work : ORR.part);

  /** The segment a record orbits as a moon: a part's housing segment; a work item's segment when it is `of` a segment or of a part housed in one. */
  function moonHost(m, id) {
    const n = m.nodes[id], r = m.rel[id] || {};
    const seg = (x) => (x && m.nodes[x] && m.nodes[x].kind === "segment" ? x : null);
    if (!n) return null;
    if (n.kind === "part") return seg(r.housed_in);
    if (n.kind === "work_item" && r.of && m.nodes[r.of]) return m.nodes[r.of].kind === "part" ? seg((m.rel[r.of] || {}).housed_in) : seg(r.of);
    return null;
  }
  /** An energy-defined load case (its source gives energy_j) with a contact segment (contact_in, else zone_in) comes in as a meteor. */
  function meteorTarget(m, id) {
    const n = m.nodes[id], r = m.rel[id] || {}, rec = m.recs[id] || {};
    if (!n || n.kind !== "load_case" || typeof rec.energy_j !== "number") return null;
    const t = r.contact_in || r.zone_in;
    return t && m.nodes[t] && m.nodes[t].kind === "segment" ? t : null;
  }

  /**
   * The orrery's arms: where a segment has several children each child starts its own arm; a single child continues its parent's arm. An arm
   * is [from (the parent segment, null for the root's first), joint, segment, joint, segment, ...]; a joint inside a segment (the toe) ends
   * the arm of its segment, or starts its own when the segment has children.
   */
  function orreryArms(t) {
    const arms = [];
    const walk = (s, arm) => {
      const kids = t.down[s] || [], inner = t.inner[s] || [];
      if (kids.length === 1 && !(arm === null)) { arm.push(kids[0][0], kids[0][1]); walk(kids[0][1], arm); }
      else for (const [j, c] of kids) { const a = [s, j, c]; arms.push(a); walk(c, a); }
      for (const j of inner) { if (arm && !kids.length) arm.push(j); else arms.push([s, j]); }
    };
    for (const r of t.roots) walk(r, null);
    return arms;
  }

  /**
   * Orrery positions: {pos: {id: {x, y, r}}, arms, ghost: {id: {x, y, r}}, links: {interface: [a, b]}, paths: {harness run: [ids]}, trails:
   * {load case: {x, y}}, rings: {segment: [radii]}, belt: {cx, cy, a, b}, centre: {x, y}, placedBy: {id: rule}}.
   * The root sits at the centre. Each segment whose first child is not bilateral continues up the midline; every other child is a branch,
   * given a sector of the left-hand fan (the robot's right side, viewed from the front) in proportion to the room its subtree needs, branches
   * attached higher up taking the upper sectors. Bilateral branches are drawn once and mirrored to the right as a ghost. Segments sit on
   * rings by depth; each arm curls in one direction as it goes outward. Moons orbit their segment on rings of up to six. Meteors stand
   * off their target along the outward direction from the root, turned aside when that place is taken. The belt holds every other load
   * case and anything the rules do not place. If any two discs come closer than `gap`, the rings are spread and the layout repeated.
   */
  function orrery(m, gap) {
    gap = gap === undefined ? ORR.gap : gap;
    const t = bodyTree(m.graph), ids = Object.keys(m.nodes).sort(cmp);
    const R = {}, placedBy = {};
    for (const id of ids) {
      const k = m.nodes[id].kind;
      R[id] = k === "segment" ? segRadius(m.target[id]) : k === "joint" ? ORR.joint : k === "load_case" ? (meteorTarget(m, id) ? meteorRadius(m.recs[id].energy_j) : ORR.star)
        : k === "work_item" ? ORR.work : k === "part" ? ORR.part : ORR.star;
    }
    // moons, and each segment's system radius
    const moons = {};
    for (const id of ids) { const h = moonHost(m, id); if (h) (moons[h] = moons[h] || []).push(id); }
    for (const h of Object.keys(moons)) moons[h].sort((a, b) => (m.nodes[a].kind === "part" ? 0 : 1) - (m.nodes[b].kind === "part" ? 0 : 1) || cmp(a, b));
    const ring = (s, tier) => R[s] + ORR.work + gap + tier * (2 * ORR.work + gap);
    const sys = {};
    for (const s of t.order) if (m.nodes[s] && m.nodes[s].kind === "segment") sys[s] = moons[s] ? ring(s, Math.ceil(moons[s].length / ORR.tier) - 1) + ORR.work : R[s];
    // midline and branches
    const bilateral = (s) => ((m.recs[s] || {}).sides || []).length === 2;
    const kids = (s) => (t.down[s] || []).map(([j, c]) => c);
    const size = (s) => 1 + kids(s).reduce((a, c) => a + size(c), 0);
    const width = (s) => Math.max(2 * sys[s] + gap, kids(s).reduce((a, c) => a + width(c), 0));
    const midline = new Set(), branches = []; // [child, attach depth]
    const dep = Object.assign({}, t.depth); // a second root (the model has one) hangs off the first as a branch, one ring out
    const deepen = (s) => { dep[s] += 1; kids(s).forEach(deepen); };
    for (const extra of t.roots.slice(1)) { deepen(extra); branches.push([extra, 0]); }
    for (const root of t.roots.slice(0, 1)) {
      let s = root;
      for (;;) {
        midline.add(s);
        const ks = kids(s).slice().sort((a, b) => (bilateral(a) ? 1 : 0) - (bilateral(b) ? 1 : 0) || size(b) - size(a) || cmp(a, b));
        const next = ks.length && !bilateral(ks[0]) ? ks[0] : null;
        for (const c of ks) if (c !== next) branches.push([c, dep[s]]);
        if (!next) break;
        s = next;
      }
    }
    branches.sort((a, b) => b[1] - a[1] || cmp(a[0], b[0]));
    const ang = {};
    const [f0, f1] = ORR.fan, total = branches.reduce((a, [c]) => a + width(c), 0) || 1;
    let at = f0;
    const mid = (f0 + f1) / 2;
    const fac = {}; // a hop's length factor: the midline long, a branch off the root (a leg) a little less, any other branch (an arm) shorter
    const sector = (s, a0, a1, dir, d0, f) => { // a0 > a1: the fan runs from the top round the left to the bottom
      ang[s] = (a0 + a1) / 2 + dir * ORR.twist * (dep[s] - d0);
      fac[s] = f;
      let a = a0;
      const ks = kids(s).slice().sort(cmp), w = ks.reduce((x, c) => x + width(c), 0) || 1;
      for (const c of ks) { const span = (a1 - a0) * width(c) / w; sector(c, a, a + span, dir, d0, f); a += span; }
    };
    for (const [c, d] of branches) {
      const span = (f1 - f0) * width(c) / total;
      const centre = at + span / 2;
      sector(c, at, at + span, centre > mid ? -1 : 1, dep[c], d === 0 ? ORR.leg : ORR.limb); // curl towards the fan's middle
      at += span;
    }
    for (const s of midline) { ang[s] = -Math.PI / 2 + ORR.midTwist * dep[s]; fac[s] = ORR.spine; }
    const segIds = Object.keys(ang).sort(cmp);
    const jointOf = {}; // child segment -> joint
    for (const [c, [j]] of Object.entries(t.up)) jointOf[c] = j;
    const parentOf = (c) => (t.up[c] && m.nodes[t.up[c][1]] ? t.up[c][1] : null);
    // each segment one hop from its parent, in its own direction: room for both systems and a joint between, times its factor
    const byDepth = segIds.slice().sort((a, b) => dep[a] - dep[b] || cmp(a, b));
    const hop = (p, c) => ((p ? sys[p] : sys[t.roots[0]] || 0) + sys[c] + 2 * ORR.joint + 3 * gap) * ORR.air * fac[c];
    const discsOf = (P) => Object.entries(P).map(([id, p]) => ({ id, ...p }));
    const clash = (P) => {
      const v = discsOf(P);
      for (let i = 0; i < v.length; i++) for (let j = i + 1; j < v.length; j++) {
        const a = v[i], b = v[j];
        if (Math.hypot(a.x - b.x, a.y - b.y) < a.r + b.r + gap - 1e-9) return [a.id, b.id];
      }
      return null;
    };
    let spread = 1, pos;
    for (let iter = 0; iter < 60; iter++) {
      pos = {};
      for (const s of byDepth) {
        const p = parentOf(s), base = p && pos[p] ? pos[p] : { x: 0, y: 0 }, L = s === t.roots[0] ? 0 : hop(p, s) * spread;
        pos[s] = { x: base.x + L * Math.cos(ang[s]), y: base.y + L * Math.sin(ang[s]), r: R[s] };
        placedBy[s] = midline.has(s) ? "midline" : "branch";
      }
      for (const c of segIds) { // the joint into a segment sits in the gap between its parent's system and its own
        const p = parentOf(c), j = jointOf[c];
        if (!p || !j || pos[j]) continue;
        const a = pos[p], b = pos[c], L = Math.hypot(b.x - a.x, b.y - a.y) || 1, free = L - sys[p] - sys[c];
        const f = (sys[p] + free / 2) / L;
        pos[j] = { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f, r: R[j] };
        placedBy[j] = "hinge";
      }
      for (const s of segIds) for (const j of t.inner[s] || []) { // a joint inside a segment, just outside its system, onward from its parent
        const p = pos[s], q = parentOf(s) ? pos[parentOf(s)] : { x: 0, y: 0 }, L = Math.hypot(p.x - q.x, p.y - q.y);
        const ux = L ? (p.x - q.x) / L : 0, uy = L ? (p.y - q.y) / L : -1, d = sys[s] + gap + R[j];
        const k = (t.inner[s] || []).indexOf(j);
        const a = Math.atan2(uy, ux) + k * 0.5;
        pos[j] = { x: p.x + Math.cos(a) * d, y: p.y + Math.sin(a) * d, r: R[j] };
        placedBy[j] = "inner";
      }
      for (const s of segIds) for (const [k, id] of (moons[s] || []).entries()) {
        const tier = Math.floor(k / ORR.tier), slot = k % ORR.tier, rr = ring(s, tier);
        const a = ang[s] + Math.PI / ORR.tier * (tier % 2) + 2 * Math.PI * slot / ORR.tier + Math.PI / 2;
        pos[id] = { x: pos[s].x + Math.cos(a) * rr, y: pos[s].y + Math.sin(a) * rr, r: R[id] };
        placedBy[id] = "moon";
      }
      const hit = clash(pos);
      if (!hit) break;
      spread *= 1.12;
    }
    // meteors: off their target, along the outward direction from the root, turned aside when the place is taken
    const trails = {};
    const meteors = ids.filter((id) => meteorTarget(m, id)).sort((a, b) => cmp(meteorTarget(m, a), meteorTarget(m, b)) || (m.recs[b].energy_j - m.recs[a].energy_j) || cmp(a, b));
    const free = (x, y, r) => Object.values(pos).every((q) => Math.hypot(q.x - x, q.y - y) >= q.r + r + gap);
    const tailHits = (x, y, ux, uy, L) => segIds.filter((s) => { // segments a tail would cross
      const q = pos[s], px = q.x - x, py = q.y - y, along = px * ux + py * uy;
      if (along < 0 || along > L) return false;
      return Math.abs(px * uy - py * ux) < sys[s];
    }).length;
    for (const id of meteors) {
      const tg = meteorTarget(m, id), p = pos[tg], L0 = Math.hypot(p.x, p.y);
      const base = L0 > 1e-6 ? Math.atan2(p.y, p.x) : Math.PI / 2;
      const r = R[id], tl = 50 + (m.recs[id].energy_j || 0) / 9;
      let best = null;
      for (let ring2 = 0; ring2 < 40 && !best; ring2++) {
        const d = sys[tg] + gap + r + ring2 * (2 * r + gap);
        const cands = [];
        for (let k = 0; k <= 12; k++) for (const sgn of k ? [1, -1] : [1]) {
          const a = base + sgn * k * 0.3, x = p.x + Math.cos(a) * d, y = p.y + Math.sin(a) * d;
          if (free(x, y, r)) cands.push({ a, x, y, hits: tailHits(x, y, Math.cos(a), Math.sin(a), tl), k });
        }
        cands.sort((u, v) => u.hits - v.hits || u.k - v.k || u.a - v.a);
        if (cands.length) best = cands[0];
      }
      pos[id] = { x: best.x, y: best.y, r };
      trails[id] = { x: best.x + Math.cos(best.a) * tl, y: best.y + Math.sin(best.a) * tl };
      placedBy[id] = "meteor";
    }
    // the ghost: each bilateral branch mirrored across the midline
    const ghost = {};
    const mirror = (s) => {
      ghost[s] = { x: -pos[s].x, y: pos[s].y, r: R[s] };
      const j = jointOf[s];
      if (j && pos[j] && !ghost[j]) ghost[j] = { x: -pos[j].x, y: pos[j].y, r: R[j] };
      for (const ij of t.inner[s] || []) ghost[ij] = { x: -pos[ij].x, y: pos[ij].y, r: R[ij] };
      kids(s).forEach(mirror);
    };
    for (const [c] of branches) if (bilateral(c)) mirror(c);
    // the belt: an ellipse around everything, holding every record not yet placed (load cases first)
    const all = Object.values(pos).concat(Object.values(ghost));
    const bx0 = Math.min(0, ...all.map((p) => p.x - p.r)), bx1 = Math.max(0, ...all.map((p) => p.x + p.r));
    const by0 = Math.min(0, ...all.map((p) => p.y - p.r)), by1 = Math.max(0, ...all.map((p) => p.y + p.r));
    const rest = ids.filter((id) => !pos[id] && !["interface", "harness_run"].includes(m.nodes[id].kind))
      .sort((a, b) => (m.nodes[a].kind === "load_case" ? 0 : 1) - (m.nodes[b].kind === "load_case" ? 0 : 1) || cmp(a, b));
    let ba = (bx1 - bx0) / 2 + 40 + gap, bb = (by1 - by0) / 2 + 40 + gap;
    const bcx = (bx0 + bx1) / 2, bcy = (by0 + by1) / 2;
    const step = rest.length <= 36 ? ORR.beltStep : 2 * Math.PI / rest.length;
    for (let iter = 0; iter < 80; iter++) {
      const P = {};
      rest.forEach((id, k) => { const a = ORR.beltStart + k * step; P[id] = { x: bcx + ba * Math.cos(a), y: bcy + bb * Math.sin(a), r: R[id] }; });
      if (!clash(Object.assign({}, pos, P)) || iter === 79) { Object.assign(pos, P); break; }
      ba *= 1.06; bb *= 1.06;
    }
    for (const id of rest) placedBy[id] = m.nodes[id].kind === "load_case" ? "belt" : "belt (not placed by the orrery's rules)";
    for (const id of Object.keys(trails)) { // a tail reaches back to just past the belt
      const p = pos[id], dx = trails[id].x - p.x, dy = trails[id].y - p.y, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L;
      const A = (ux * ux) / (ba * ba) + (uy * uy) / (bb * bb), B = 2 * ((p.x - bcx) * ux / (ba * ba) + (p.y - bcy) * uy / (bb * bb));
      const Cc = ((p.x - bcx) ** 2) / (ba * ba) + ((p.y - bcy) ** 2) / (bb * bb) - 1.1 * 1.1;
      const t = (-B + Math.sqrt(Math.max(0, B * B - 4 * A * Cc))) / (2 * A);
      const tl = Math.min(Math.max(40, t), 50 + (m.recs[id].energy_j || 0) / 9); // a short tail: 110 units at 540 J, never past the belt
      trails[id] = { x: p.x + ux * tl, y: p.y + uy * tl };
    }
    const links = {}, paths = {};
    for (const id of ids) {
      const k = m.nodes[id].kind, r = m.rel[id] || {};
      if (k === "interface") { links[id] = r.between.filter((e) => pos[e]); placedBy[id] = "link"; }
      if (k === "harness_run") { paths[id] = ((m.recs[id] || {}).path || r.path).filter((e) => pos[e]); placedBy[id] = "path"; }
    }
    const rings = {};
    for (const s of Object.keys(moons)) rings[s] = [...new Set(moons[s].map((_, k) => ring(s, Math.floor(k / ORR.tier))))];
    return { pos, arms: orreryArms(t), ghost, links, paths, trails, rings, belt: { cx: bcx, cy: bcy, a: ba, b: bb }, centre: { x: 0, y: 0 }, placedBy, gap };
  }

  /* ---- Ariadne's thread: one spiral through the nine stations */
  const THR = { U: 420, t0: 1.3, dt: 1.7, a: 0.12, b: 0.0575, collapse: 12, bead: { segment: 7.5, joint: 4.5, load_case: 5, part: 7.5, interface: 5, harness_run: 5, work_item: 11 }, station: 14 };
  const KIND_ORDER = ["segment", "joint", "load_case", "part", "interface", "harness_run", "work_item"];
  /** The spiral's point at parameter t, in world units. */
  function spiralAt(t) { const a = t - Math.PI / 2, r = (THR.a + THR.b * t) * THR.U; return { x: Math.cos(a) * r, y: Math.sin(a) * r }; }
  function stationT(i) { return THR.t0 + THR.dt * i; }
  /**
   * Thread positions: {pos: {id: {x, y, r}}, stations: [{x, y, r, t, collapsed, count, beads: [ids]}], station: {id: index}, unplaced: [ids]}.
   * Each record is a bead in a rosette round its station; a station with more than 12 records shows them collapsed into one bead with a
   * count, and fans them out in rings round it when `open` names it. Records the table does not place gather, collapsed, at the spiral's centre.
   */
  function threadLayout(m, open) {
    const ids = Object.keys(m.nodes).sort(cmp), st = {}, by = STATIONS.map(() => []), unplaced = [];
    for (const id of ids) { const s = stationOfRecord(id, m.recs); if (s === null) unplaced.push(id); else { st[id] = s; by[s].push(id); } }
    const korder = (id) => { const k = KIND_ORDER.indexOf(m.nodes[id].kind); return k < 0 ? KIND_ORDER.length : k; };
    const pos = {}, stations = [];
    STATIONS.forEach((name, i) => {
      const t = stationT(i), c = spiralAt(t), list = by[i].slice().sort((a, b) => korder(a) - korder(b) || cmp(a, b)), n = list.length;
      const out = Math.atan2(c.y, c.x);
      const S = { name, x: c.x, y: c.y, r: THR.station, t, collapsed: n > THR.collapse, count: n, beads: list };
      stations.push(S);
      if (!n) return;
      if (n <= THR.collapse) {
        const rr = (0.055 + 0.0045 * n) * THR.U, a0 = t - Math.PI / 2;
        list.forEach((id, j) => { const a = a0 + 2 * Math.PI * (j + 0.5) / n; pos[id] = { x: c.x + Math.cos(a) * rr, y: c.y + Math.sin(a) * rr, r: THR.bead[m.nodes[id].kind] || 5 }; });
      } else if (open !== i) {
        const rr = 0.06 * THR.U;
        list.forEach((id) => { pos[id] = { x: c.x + Math.cos(out) * rr, y: c.y + Math.sin(out) * rr, r: (THR.bead[m.nodes[id].kind] || 5) * 0.6, stacked: true }; });
        S.stack = { x: c.x + Math.cos(out) * rr, y: c.y + Math.sin(out) * rr };
      } else { // fanned: concentric rings round the station, as many as it takes, the first starting outward
        let k = 0, row = 0;
        while (k < n) {
          const rr = (0.075 + 0.045 * row) * THR.U, cap = Math.max(1, Math.floor(2 * Math.PI * rr / 19)), take = Math.min(cap, n - k);
          for (let q = 0; q < take; q++) {
            const a = out + 2 * Math.PI * q / take + (row % 2) * Math.PI / take, id = list[k + q];
            pos[id] = { x: c.x + Math.cos(a) * rr, y: c.y + Math.sin(a) * rr, r: Math.min(7.5, THR.bead[m.nodes[id].kind] || 5) };
          }
          k += take; row++;
        }
      }
    });
    unplaced.forEach((id) => { pos[id] = { x: 0, y: 0, r: 4, stacked: true }; });
    return { pos, stations, station: st, unplaced };
  }

  /** The bounds of a set of discs (and points with r 0): {x0, y0, x1, y1}. */
  function discBounds(list) {
    if (!list.length) return { x0: -1, y0: -1, x1: 1, y1: 1 };
    return { x0: Math.min(...list.map((p) => p.x - p.r)), y0: Math.min(...list.map((p) => p.y - p.r)),
      x1: Math.max(...list.map((p) => p.x + p.r)), y1: Math.max(...list.map((p) => p.y + p.r)) };
  }
  /** The camera that fits bounds b into a w x h viewport with a margin: {x, y (the world point at the centre), z (pixels per world unit)}. */
  function fitCamera(b, w, h, margin) {
    margin = margin === undefined ? 24 : margin;
    const bw = Math.max(1, b.x1 - b.x0), bh = Math.max(1, b.y1 - b.y0);
    return { x: (b.x0 + b.x1) / 2, y: (b.y0 + b.y1) / 2, z: Math.min((w - 2 * margin) / bw, (h - 2 * margin) / bh) };
  }
  /** The orrery's discs and everything drawn around them, for fitting. */
  function orreryBounds(o) {
    return discBounds(Object.values(o.pos).concat(Object.values(o.ghost), Object.values(o.trails).map((p) => ({ ...p, r: 0 })),
      [{ x: o.belt.cx - o.belt.a, y: o.belt.cy - o.belt.b, r: 0 }, { x: o.belt.cx + o.belt.a, y: o.belt.cy + o.belt.b, r: 0 }]));
  }
  /**
   * The orrery for a viewport: the gap between discs is widened until it is at least 4 px at the fitted zoom (G-B3), so the result
   * depends on the viewport's size. Returns the orrery with its fitted camera.
   */
  function orreryFit(m, w, h) {
    let gap = ORR.gap, o, cam;
    for (let i = 0; i < 8; i++) {
      o = orrery(m, gap);
      cam = fitCamera(orreryBounds(o), w, h);
      if (gap * cam.z >= 4.5) break;
      gap = 4.6 / cam.z;
    }
    o.camera = cam;
    return o;
  }
  /** The thread view's bounds: its beads and stations, with room round each station for its label. */
  function threadBounds(t) {
    return discBounds(Object.values(t.pos).concat(t.stations.map((s) => ({ x: s.x, y: s.y, r: s.r + 70 }))));
  }

  /* ---- region colours. The segment and joint regions are the prototype's (docs/briefs/architecture/thread-viewer-assets/
   * prototype-2026-12-01.html, its REG and add() calls): no record carries a region. The colours are roadmap/tags.yaml's, served in the scene. */
  const REGION_OF = { "seg.pelvis": "pelvis", "seg.abdomen": "torso", "seg.thorax": "torso", "seg.head_neck": "head", "seg.upper_arm": "arm",
    "seg.forearm": "arm", "seg.hand": "hand", "seg.thigh": "leg", "seg.shank": "leg", "seg.foot": "foot", "jnt.lumbosacral": "spine",
    "jnt.thoracolumbar": "spine", "jnt.cervicothoracic": "neck", "jnt.shoulder": "arm", "jnt.elbow": "arm", "jnt.wrist": "arm", "jnt.hip": "pelvis",
    "jnt.knee": "leg", "jnt.ankle": "foot", "jnt.toe": "foot" };
  const NIGHT = "#05080f"; // the scene's ground (the prototype's --bg)
  const LIFT_CONTRAST = 4.5; // WCAG's AA ratio for text: a gem that reads against the night as text would
  function rgbOf(hex) { const v = parseInt(String(hex).slice(1), 16); return [v >> 16, (v >> 8) & 255, v & 255]; }
  function luminance(hex) {
    const c = rgbOf(hex).map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function contrast(a, b) { const x = luminance(a), y = luminance(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  /** A colour mixed toward white in 5 % steps until it keeps LIFT_CONTRAST against the night: {colour, lift (the white fraction), contrast}. */
  function liftColour(hex) {
    const base = rgbOf(hex);
    for (let f = 0; f <= 1.0001; f += 0.05) {
      const c = "#" + base.map((x) => Math.round(x + (255 - x) * f).toString(16).padStart(2, "0")).join("");
      const r = contrast(c, NIGHT);
      if (r >= LIFT_CONTRAST) return { colour: c, lift: Math.round(f * 100) / 100, contrast: Math.round(r * 100) / 100 };
    }
    return { colour: "#ffffff", lift: 1, contrast: contrast("#ffffff", NIGHT) };
  }
  /** Each region's drawn colour: {region: {source, colour, lift, contrast}}. */
  function regionColours(tags) {
    const out = {};
    for (const [k, v] of Object.entries(tags || {}).sort()) if (typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v)) out[k] = Object.assign({ source: v.toLowerCase() }, liftColour(v.toLowerCase()));
    return out;
  }

  /* ---- labels: placed without overlap (G-B11) */
  const LABEL_CANDS = {
    below: (q) => [q.x - q.w / 2, q.y + q.r + 3], above: (q) => [q.x - q.w / 2, q.y - q.r - 3 - q.h],
    right: (q) => [q.x + q.r + 5, q.y - q.h / 2], left: (q) => [q.x - q.r - 5 - q.w, q.y - q.h / 2],
    "below-right": (q) => [q.x + q.r * 0.7, q.y + q.r * 0.7 + 2], "below-left": (q) => [q.x - q.r * 0.7 - q.w, q.y + q.r * 0.7 + 2],
    "above-right": (q) => [q.x + q.r * 0.7, q.y - q.r * 0.7 - 2 - q.h], "above-left": (q) => [q.x - q.r * 0.7 - q.w, q.y - q.r * 0.7 - 2 - q.h],
    at: (q) => [q.x - q.w / 2, q.y - q.h / 2],
  };
  const LABEL_PAD = 2; // px kept between a label and a disc or another label
  /**
   * reqs: [{key, w, h, x, y, r (the anchor's disc), cands (names from LABEL_CANDS, or [x, y] for a box centred there), pri}]; discs: [{x, y, r}]; area: {x0, y0, x1, y1}; avoid:
   * [{x0, y0, x1, y1}]. Higher priority first, then key; each label takes its first candidate box that stays inside the area and clears every
   * placed box, every disc and every avoided rectangle by LABEL_PAD; a label with none is hidden. Returns {placed: [{key, x, y, w, h, cand}],
   * hidden: [keys]}, the same for the same input in any order.
   */
  function placeLabels(reqs, discs, area, avoid) {
    const CELL = 48, grid = new Map();
    const cells = (x0, y0, x1, y1, f) => { for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let j = Math.floor(y0 / CELL); j <= Math.floor(y1 / CELL); j++) f(i + "," + j); };
    const put = (item, x0, y0, x1, y1) => cells(x0, y0, x1, y1, (c) => { let a = grid.get(c); if (!a) grid.set(c, (a = [])); a.push(item); });
    for (const d of discs) put({ d }, d.x - d.r, d.y - d.r, d.x + d.r, d.y + d.r);
    const hits = (b) => {
      let hit = false;
      cells(b.x0 - LABEL_PAD, b.y0 - LABEL_PAD, b.x1 + LABEL_PAD, b.y1 + LABEL_PAD, (c) => {
        if (hit) return;
        for (const it of grid.get(c) || []) {
          if (it.d) { const d = it.d, cx = Math.max(b.x0, Math.min(d.x, b.x1)), cy = Math.max(b.y0, Math.min(d.y, b.y1)); if (Math.hypot(cx - d.x, cy - d.y) < d.r + LABEL_PAD) { hit = true; return; } }
          else if (b.x0 < it.x1 + LABEL_PAD && it.x0 < b.x1 + LABEL_PAD && b.y0 < it.y1 + LABEL_PAD && it.y0 < b.y1 + LABEL_PAD) { hit = true; return; }
        }
      });
      return hit;
    };
    const placed = [], hidden = [];
    const order = reqs.slice().sort((a, b) => (b.pri || 0) - (a.pri || 0) || cmp(a.key, b.key));
    for (const q of order) {
      let done = false;
      for (const name of q.cands || ["below"]) {
        const f = Array.isArray(name) ? () => [name[0] - q.w / 2, name[1] - q.h / 2] : LABEL_CANDS[name]; // [x, y]: a box centred there
        if (!f) continue;
        const [x, y] = f(q), b = { x0: x, y0: y, x1: x + q.w, y1: y + q.h };
        if (b.x0 < area.x0 || b.y0 < area.y0 || b.x1 > area.x1 || b.y1 > area.y1) continue;
        if ((avoid || []).some((a) => b.x0 < a.x1 && a.x0 < b.x1 && b.y0 < a.y1 && a.y0 < b.y1)) continue;
        if (hits(b)) continue;
        put(b, b.x0, b.y0, b.x1, b.y1);
        placed.push({ key: q.key, x, y, w: q.w, h: q.h, cand: Array.isArray(name) ? "point" : name });
        done = true;
        break;
      }
      if (!done) hidden.push(q.key);
    }
    return { placed, hidden };
  }

  /** Disc pairs closer than `margin` px at zoom z: [[a, b, the shortfall]]. */
  function overlaps(pos, z, margin) {
    const v = Object.entries(pos), out = [];
    for (let i = 0; i < v.length; i++) for (let j = i + 1; j < v.length; j++) {
      const [a, p] = v[i], [b, q] = v[j], d = Math.hypot(p.x - q.x, p.y - q.y) * z, need = (p.r + q.r) * z + margin;
      if (d < need - 1e-6) out.push([a, b, need - d]);
    }
    return out;
  }

  window.FreyjaLogic = { schemaTable, parseStl, idRoute, KINDS, ID_SRC, kindOf, findIds, findLinks, trimTail, addressParts, pointerOf, routeParse, routeFormat, sectionOf, resolveRelative, slugger,
    esc, splitFrontMatter, renderMarkdown, STATUS, statusInfo, treeOf, subtree, areaOf, groupByArea, schemaDescription, fmtBytes, ago,
    RECORD_PREFIX, graphEdges, relations, bodyTree, neighbourhood, sourceOf, recordOfAddress, lensCounts, STATIONS, stationOfSource, stationOfRecord,
    LIGHTS, LIGHT_RANK, LIGHT_COLOUR, LIGHT_WORD, WORK_LIGHT, lights, threadState, threadModel, ORR, segRadius, meteorRadius, moonHost, meteorTarget,
    orreryArms, orrery, THR, spiralAt, stationT, threadLayout, discBounds, fitCamera, orreryBounds, orreryFit, threadBounds, overlaps,
    REGION_OF, NIGHT, LIFT_CONTRAST, contrast, liftColour, regionColours, LABEL_CANDS, LABEL_PAD, placeLabels };
})();
