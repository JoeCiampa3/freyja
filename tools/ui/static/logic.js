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

  const LIB = { decisions: "decisions", memos: "memos", briefs: "briefs", schemas: "schemas", checks: "checks" };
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
        return p === null ? { name: "notfound", hash } : opt({ name: "files", path: p }, ["at", "h"]);
      }
      case "address": { const a = dec(rest); return a ? { name: "address", address: a } : { name: "notfound", hash }; }
      case "thread": {
        if (seg.length === 1) return { name: "thread" };
        const id = dec(seg[1]);
        if (seg.length === 2) return opt({ name: "record", id }, ["focus", "edge"]);
        if (seg.length === 3 && seg[2] === "why") return { name: "why", id };
        return { name: "notfound", hash };
      }
      case "impact": { const r = { name: "impact" }; if (q.get("a")) r.a = q.get("a"); const e = q.getAll("edit"); if (e.length) r.edits = e; return r; }
      case "lineage": { const p = dec(rest); return p ? { name: "lineage", path: p } : { name: "notfound", hash }; }
      case "body": return { name: "body" };
      case "library": {
        if (seg.length === 2 && LIB[seg[1]]) return { name: LIB[seg[1]] };
        if (seg.length === 3 && LIB_ONE[seg[1]]) { const v = dec(seg[2]); const r = { name: seg[1] }; r[LIB_ONE[seg[1]]] = v; return r; }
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
      case "files": return "#/files" + (r.path ? "/" + enc(r.path) : "") + qs([["at", r.at], ["h", r.h]]);
      case "address": return "#/address/" + enc(r.address);
      case "thread": return "#/thread";
      case "record": return "#/thread/" + enc(r.id) + qs([["focus", r.focus], ["edge", r.edge]]);
      case "why": return "#/thread/" + enc(r.id) + "/why";
      case "impact": return "#/impact" + qs([["a", r.a], ...(r.edits || []).map((e) => ["edit", e])]);
      case "lineage": return "#/lineage/" + enc(r.path);
      case "body": return "#/body";
      case "decisions": case "memos": case "briefs": case "schemas": case "checks": return "#/library/" + r.name;
      case "decision": return "#/library/decision/" + enc(r.id);
      case "memo": return "#/library/memo/" + enc(r.n);
      case "schema": return "#/library/schema/" + enc(r.id);
      default: return r.hash || "#/home";
    }
  }

  /** The section a route belongs to, for the top bar. */
  function sectionOf(r) {
    return { home: "home", search: "search", files: "files", address: "files", lineage: "files", thread: "thread", record: "thread", why: "thread", impact: "thread",
      body: "body" }[r.name] || (["decisions", "memos", "briefs", "schemas", "checks", "decision", "memo", "schema"].includes(r.name) ? "library" : "");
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
    const md = new marked.Marked({ gfm: true, breaks: false });
    const target = (href) => {
      const h = String(href || "").trim();
      if (/^(https?:|mailto:)/i.test(h)) return { href: h, external: true };
      if (h.startsWith("#/")) return { href: h };
      if (h.startsWith("#")) return { href: self(h.slice(1)) };
      if (/^[a-z][a-z0-9+.-]*:/i.test(h)) return null; // every other scheme (script, data, file, ...) is dropped
      const p = opts.base !== undefined ? resolveRelative(opts.base, h) : null;
      if (p !== null && (known.paths.has(p) || known.dirs.has(p.replace(/\/$/, "")))) {
        const frag = h.includes("#") ? h.split("#")[1] : "";
        return { href: routeFormat({ name: "files", path: p.replace(/\/$/, ""), h: frag || undefined }), path: p };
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
          return "<h" + t.depth + ' id="h-' + esc(s) + '">' + inner + '<a class="hanchor" href="' + esc(self(s)) + '" aria-label="Link to this heading">¶</a></h' + t.depth + ">\n";
        },
      },
    });
    return { html: md.parse(String(src || "")), toc, broken };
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

  window.FreyjaLogic = { KINDS, ID_SRC, kindOf, findIds, findLinks, trimTail, addressParts, pointerOf, routeParse, routeFormat, sectionOf, resolveRelative, slugger,
    esc, splitFrontMatter, renderMarkdown, STATUS, statusInfo, treeOf, subtree, areaOf, groupByArea, schemaDescription, fmtBytes, ago };
})();
