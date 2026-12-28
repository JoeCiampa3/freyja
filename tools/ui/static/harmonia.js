/*
 * The Harmonia tab (body plans brief 1, Joe's addition; the front page redesigned in memo 122): the body plan board, from /api/ui/harmonia
 * (tools/ui/harmoniaview.py), which serves the committed bodyplan/derived/level0.json, each segment's distinct contents (configs) and each
 * plan's pick into them, and says whether the board is stale. Two pages:
 *   #/harmonia          the front page: the top body plans as a compact table, each segment's fill printed in a cell shaded by how full it
 *                       is within its band (a legend bar beside it), a clickable body diagram that ranks the table by one segment (best or
 *                       worst first) and lists that segment's distinct contents, and below them, side by side, what decides the ranking and
 *                       the fit-outs. Keys: p opens the selected plan (the leader by default), w flips best and worst, Esc clears the
 *                       segment, + and - show more or fewer rows.
 *   #/harmonia/<id>     one body plan (bp.), fit-out (fo.) or split (sp.), laid out across the screen; p, b or Esc goes back to the board.
 * Memo 158: a switch for each working pick (bodyplan/picks.yaml) keeps only the plans that carry it, a fold explains them, and a chosen segment also
 * lists the slot map: which motors have room there alone and which way they can point.
 * A segment with zones (bodyplan/zones.yaml: the thorax inside and outside the ribcage) also shows each zone's fill, the zone of every tenant,
 * and the fill a zone would reach if every tenant with no zone went there.
 * app.js hands render() its page kit (U); the board's choices (rows shown, the segment, best or worst, the zone columns, the selected plan)
 * are kept with U.pref so the board comes back as it was left. Nothing here computes a fill: every number is the build's. A cell's shade is
 * the only thing derived here, from the fill and the policy's lines.
 */
(function () {
  "use strict";
  const BUILD = "python tools/fy bodyplan build";
  const BANDS = ["clear", "tight", "over", "blocked"];
  const SCALE = 120; // a fill bar spans 0 to 120 % of usable volume; fuller segments run off its end and say so
  const ROWS = [5, 10, 25, 50, 100, 0]; // rows shown on the front page (10 at first); 0 is every plan
  const BODY_ORDER = ["seg.head_neck", "seg.thorax", "seg.abdomen", "seg.pelvis", "seg.upper_arm", "seg.forearm", "seg.hand", "seg.thigh", "seg.shank", "seg.foot"];
  // each band's shade runs light (roomy) to dark (nearly at the band's upper line); blocked is flat grey
  const PALETTE = { clear: ["#dcf1d3", "#1d6a37"], tight: ["#fde7a8", "#a85a07"], over: ["#fac2b9", "#86160f"], blocked: ["#7d7c77", "#7d7c77"] };
  const tail = (id) => String(id).split(".").slice(1).join(".");
  const short = (id) => String(id).split(".").pop();
  const label = (seg) => tail(seg).replace(/_/g, " ");
  const fmt = (x, n) => (x === null || x === undefined ? "—" : Number(x).toFixed(n));
  const signed = (x, n) => (x > 0 ? "+" : "") + fmt(x, n);
  const link = (U, id, text) => U.h("a", { href: "#/harmonia/" + encodeURIComponent(id), title: id }, text || id);
  const SVGNS = "http://www.w3.org/2000/svg";
  function svg(tag, attrs, ...kids) {
    const e = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v);
    for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) e.append(c.nodeType ? c : document.createTextNode(String(c)));
    return e;
  }

  function pill(U, band) { return U.h("span", { class: "hpill b-" + band }, band); }

  /* ---------------------------------------------------------------- shades */
  function hex(c) { return [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)); }
  function mixHex(a, b, t) {
    const x = hex(a), y = hex(b), k = Math.max(0, Math.min(1, t));
    return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, "0")).join("");
  }
  /** Where a fill sits inside its band, 0 at the band's lower line and 1 at its upper (over runs to the end of the scale). */
  function depth(fill, band, pol) {
    const c = pol.fill_clear * 100, t = pol.fill_tight * 100;
    if (band === "clear") return fill / c;
    if (band === "tight") return (fill - c) / (t - c);
    if (band === "over") return (fill - t) / (SCALE - t);
    return 0;
  }
  function shade(fill, band, pol) {
    const p = PALETTE[band] || PALETTE.blocked;
    const bg = mixHex(p[0], p[1], depth(fill, band, pol));
    const [r, g, b] = hex(bg).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return { bg, ink: 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.32 ? "#16160f" : "#ffffff" };
  }

  /** One fill as a table cell: the number on the band's shade, and under it a hairline bar to 120 % with the clear and tight lines dotted
   *  and full solid. */
  function fillCell(U, fill, band, pol, extra) {
    const { h } = U;
    const s = shade(fill, band, pol);
    const at = (x) => (Math.min(x, SCALE) / SCALE * 100).toFixed(2) + "%";
    return h("td", Object.assign({ class: "fc b-" + band, style: "background:" + s.bg + ";color:" + s.ink, "data-fill": fmt(fill, 3),
      title: fmt(fill, 3) + " % of usable volume (" + band + "); the hairline runs to " + SCALE + " %: dotted the clear and tight lines, solid full" }, extra || {}),
      h("span", { class: "v" }, fmt(fill, 1), h("small", null, "%"), fill > SCALE ? " ▸" : ""),
      h("span", { class: "mini", "aria-hidden": "true" },
        h("i", { class: "lvl", style: "width:" + at(fill) }),
        h("i", { class: "tk", style: "left:" + at(pol.fill_clear * 100) }), h("i", { class: "tk", style: "left:" + at(pol.fill_tight * 100) }),
        h("i", { class: "tk full", style: "left:" + at(100) })));
  }

  /** One segment's fill as a wide bar against the policy's lines (the plan page). */
  function fillBar(U, fill, band, pol, big) {
    const { h } = U;
    const w = Math.min(fill, SCALE) / SCALE * 100;
    const s = shade(fill, band, pol);
    return h("div", { class: "hbarw" + (big ? " big" : ""), title: fmt(fill, 3) + " % of usable volume (" + band + "); dashed: the clear and tight lines; solid: full" },
      h("div", { class: "hbar" },
        h("div", { class: "fill", style: "width:" + w.toFixed(2) + "%;background:" + s.bg }),
        h("div", { class: "line", style: "left:" + (pol.fill_clear * 100 / SCALE * 100).toFixed(2) + "%" }),
        h("div", { class: "line", style: "left:" + (pol.fill_tight * 100 / SCALE * 100).toFixed(2) + "%" }),
        h("div", { class: "line full", style: "left:" + (100 / SCALE * 100).toFixed(2) + "%" })),
      h("span", { class: "lbl" }, fmt(fill, 2) + " %" + (fill > SCALE ? " ▸" : "")));
  }

  /** The legend: each band's run of shades on one bar from 0 to 120 %, the lines marked. */
  function legend(U, pol) {
    const { h } = U;
    const c = pol.fill_clear * 100, t = pol.fill_tight * 100, pct = (x) => (x / SCALE * 100).toFixed(2) + "%";
    const grad = "linear-gradient(90deg," + [
      PALETTE.clear[0] + " 0%", PALETTE.clear[1] + " " + pct(c), PALETTE.tight[0] + " " + pct(c), PALETTE.tight[1] + " " + pct(t),
      PALETTE.over[0] + " " + pct(t), PALETTE.over[1] + " 100%"].join(",") + ")";
    return h("div", { class: "hlegend", "aria-label": "Shade legend" },
      h("div", { class: "hlegbar", style: "background:" + grad }),
      h("div", { class: "hlegticks" }, [0, c, t, 100, SCALE].map((x) => h("span", { style: "left:" + pct(x) }, fmt(x, 0) + (x === SCALE ? "+" : "")))),
      h("div", { class: "hlegbands small" }, h("span", { style: "left:0;width:" + pct(c) }, "clear"), h("span", { style: "left:" + pct(c) + ";width:" + pct(t - c) }, "tight"),
        h("span", { style: "left:" + pct(t) + ";width:" + pct(SCALE - t) }, "over")),
      h("p", { class: "muted small" }, "% of each segment's usable volume. Lighter is roomier: the shade darkens toward the band's upper line. Grey: blocked."));
  }

  /* ---------------------------------------------------------------- the body diagram */
  // a front view, the model's right on the viewer's left; bilateral segments are drawn on both sides with the one-side number
  const SHAPES = {
    "seg.head_neck": [["ellipse", { cx: 120, cy: 38, rx: 25, ry: 31 }], ["rect", { x: 110, y: 64, width: 20, height: 22, rx: 5 }]],
    "seg.thorax": [["path", { d: "M78 90 Q120 80 162 90 L157 190 L83 190 Z" }]],
    "seg.abdomen": [["path", { d: "M84 193 L156 193 L153 240 L87 240 Z" }]],
    "seg.pelvis": [["path", { d: "M86 243 L154 243 L163 288 L120 300 L77 288 Z" }]],
    "seg.upper_arm": [["rect", { x: 49, y: 92, width: 25, height: 96, rx: 11 }], ["rect", { x: 166, y: 92, width: 25, height: 96, rx: 11 }]],
    "seg.forearm": [["rect", { x: 45, y: 192, width: 23, height: 88, rx: 10 }], ["rect", { x: 172, y: 192, width: 23, height: 88, rx: 10 }]],
    "seg.hand": [["ellipse", { cx: 56, cy: 302, rx: 12, ry: 19 }], ["ellipse", { cx: 184, cy: 302, rx: 12, ry: 19 }]],
    "seg.thigh": [["rect", { x: 82, y: 292, width: 35, height: 112, rx: 14 }], ["rect", { x: 123, y: 292, width: 35, height: 112, rx: 14 }]],
    "seg.shank": [["rect", { x: 87, y: 408, width: 27, height: 92, rx: 11 }], ["rect", { x: 126, y: 408, width: 27, height: 92, rx: 11 }]],
    "seg.foot": [["ellipse", { cx: 99, cy: 510, rx: 17, ry: 8 }], ["ellipse", { cx: 141, cy: 510, rx: 17, ry: 8 }]],
  };
  const LABEL_AT = { "seg.head_neck": [120, 42], "seg.thorax": [120, 140], "seg.abdomen": [120, 220], "seg.pelvis": [120, 270], "seg.upper_arm": [61.5, 142],
    "seg.forearm": [56.5, 238], "seg.hand": [56, 305], "seg.thigh": [99.5, 350], "seg.shank": [100.5, 456], "seg.foot": [99, 513] };

  function bodyFigure(U, d, plan, st, onPick) {
    const { h } = U;
    const pol = d.policy;
    const known = d.scope.filter((s) => SHAPES[s]);
    const others = d.scope.filter((s) => !SHAPES[s]);
    const fig = svg("svg", { class: "hfig", viewBox: "0 0 240 524", role: "group", "aria-label": "Segments of the body; choose one to rank the plans by it" });
    for (const seg of known) {
      const ps = plan.segments[seg], sh = shade(ps.fill_pct, ps.band, pol);
      const g = svg("g", { class: "hsegshape" + (st.seg === seg ? " on" : ""), "data-seg": seg, tabindex: "0", role: "button",
        "aria-pressed": st.seg === seg ? "true" : "false", "aria-label": label(seg) + " " + fmt(ps.fill_pct, 1) + " %, " + ps.band },
      svg("title", null, label(seg) + ": " + fmt(ps.fill_pct, 2) + " % (" + ps.band + ") in plan " + plan.rank + ". Choose to rank the plans by it."),
      SHAPES[seg].map(([tag, a]) => svg(tag, Object.assign({ fill: sh.bg }, a))));
      const [x, y] = LABEL_AT[seg];
      g.append(svg("text", { x, y, fill: sh.ink, "text-anchor": "middle", "dominant-baseline": "middle", class: "hfigv" }, fmt(ps.fill_pct, 1)));
      g.addEventListener("click", () => onPick(seg));
      g.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); onPick(seg); } });
      fig.append(g);
    }
    return h("div", { class: "hfigw" }, fig,
      others.length ? h("div", { class: "hothers" }, others.map((seg) => {
        const ps = plan.segments[seg], sh = shade(ps.fill_pct, ps.band, pol);
        return h("button", { type: "button", class: "hsegchip" + (st.seg === seg ? " on" : ""), "data-seg": seg, "aria-pressed": st.seg === seg ? "true" : "false",
          style: "background:" + sh.bg + ";color:" + sh.ink, onclick: () => onPick(seg) }, label(seg) + " " + fmt(ps.fill_pct, 1));
      })) : null);
  }

  /* ---------------------------------------------------------------- the plan page's pieces */
  function contents(d, p, seg) {
    const fo = d.fitouts[p.fitouts[seg]], own = fo.restates || [];
    let rows = (d.allowances[seg] || []).filter((r) => !own.includes(r.id));
    rows = rows.concat(fo.tenants);
    for (const s of Object.keys(p.splits).sort()) rows = rows.concat(d.subjects[s].splits[p.splits[s]].hosts[seg] || []);
    return rows;
  }

  function tenantName(r) {
    let n = r.name;
    if (r.count > 1) n += " ×" + r.count;
    if (r.inside_fraction < 1) n += ", " + (r.inside_fraction * 100) + " % inside";
    return n;
  }

  function fromCell(U, r) {
    if (r.from === "allowance") return U.h("span", { class: "hfrom allow", title: "every body plan carries it" }, "allowance");
    return link(U, r.from, r.from);
  }

  /** A segment's zones: one bar per zone, then what is not yet in a zone. Nothing here when the segment declares none. */
  function zoneBlock(U, d, s, seg) {
    const { h } = U;
    if (!s.zones) return null;
    const zd = d.zones[seg];
    return h("div", { class: "hzones", "data-zones": seg },
      h("p", { class: "small" }, h("b", null, "Zones"), " (bodyplan/zones.yaml, read from ", h("code", null, zd.file), " with " +
        Object.entries(zd.params).map(([k, v]) => k + " " + v).join(", ") + "):"),
      ...Object.entries(s.zones).map(([zid, z]) => h("div", { class: "hzone" },
        h("span", { class: "small", title: zd.zones[zid].at + (zd.zones[zid].use ? " · may hold: " + zd.zones[zid].use : "") },
          zid + " ", pill(U, z.band), " " + fmt(z.volume_l, 3) + " of " + z.usable_l + " l" + (z.banded === false ? " (filled solid)" : "")),
        fillBar(U, z.fill_pct, z.band, d.policy, false),
        h("span", { class: "muted small" }, " " + fmt(z.fill_if_unzoned_pct, 1) + " % if every unzoned tenant went here" +
          (zd.zones[zid].use ? " · may hold: " + zd.zones[zid].use : "")))),
      h("p", { class: "muted small" }, fmt(s.unzoned_l, 3) + " l of tenants have no zone yet; they count against the segment only" +
        (zd.walls.length ? "; the wall (" + zd.walls.join(", ") + ") is in neither zone's room." : ".")));
  }

  /** One line per segment of a plan: fill, room and mass; a click goes to the segment's card. */
  function planSummary(U, d, p, go) {
    const { h } = U;
    const order = BODY_ORDER.filter((s) => d.scope.includes(s)).concat(d.scope.filter((s) => !BODY_ORDER.includes(s)));
    return h("table", { class: "hsummary" },
      h("thead", null, h("tr", null, ["Segment", "Fill", "Volume of usable (l)", "Mass vs sheet (kg)", "Estimates"].map((c) => h("th", null, c)))),
      h("tbody", null, order.map((seg) => {
        const s = p.segments[seg];
        return h("tr", { "data-seg": seg, class: seg === p.worst_segment ? "worst" : null, onclick: () => go(seg), title: "Go to " + label(seg) },
          h("td", null, label(seg)), fillCell(U, s.fill_pct, s.band, d.policy),
          h("td", { class: "num" }, fmt(s.volume_l, 2) + " of " + s.usable_l),
          h("td", { class: "num" }, fmt(s.mass_kg, 2) + " (" + signed(s.mass_diff_kg, 2) + ")"),
          h("td", { class: "num" }, fmt(s.estimate_share_pct, 0) + " %"));
      })));
  }

  /** The segment cards of one body plan, laid out across the page. */
  function planDetail(U, d, p) {
    const { h } = U;
    const pol = d.policy;
    const order = BODY_ORDER.filter((s) => d.scope.includes(s)).concat(d.scope.filter((s) => !BODY_ORDER.includes(s)));
    const blocks = order.map((seg) => {
      const s = p.segments[seg];
      const rows = contents(d, p, seg);
      return h("section", { class: "hseg", "data-seg": seg },
        h("h3", null, label(seg), " ", pill(U, s.band), " ", h("span", { class: "muted small" }, "fit-out "), link(U, p.fitouts[seg])),
        fillBar(U, s.fill_pct, s.band, pol, true),
        h("p", { class: "small" }, fmt(s.volume_l, 3) + " l of " + s.usable_l + " l usable (" + fmt(s.fill_pct, 3) + " %); mass " + fmt(s.mass_kg, 3) +
          " kg against the sheet's " + fmt(s.sheet_mass_kg, 3) + " kg (" + signed(s.mass_diff_kg, 3) + " kg); " + fmt(s.estimate_share_pct, 0) +
          " % of the volume is estimates" + (s.heat_w ? "; " + s.heat_w + " W of heat" : "") + "."),
        zoneBlock(U, d, s, seg),
        h("table", { class: "hplan" },
          h("thead", null, h("tr", null, ["Tenant", "From", ...(s.zones ? ["Zone"] : []), "Volume (l)", "Mass (kg)", "Confidence", "Source"].map((c) => h("th", null, c)))),
          h("tbody", null, rows.map((r) => h("tr", { class: r.confidence === "estimate" ? "est" : null },
            h("td", null, tenantName(r)), h("td", null, fromCell(U, r)), ...(s.zones ? [h("td", null, r.zone || "—")] : []), h("td", { class: "num" }, fmt(r.volume_l, 3)),
            h("td", { class: "num" }, fmt(r.mass_kg, 3)), h("td", null, r.confidence), h("td", { class: "muted small" }, r.source || ""))))));
    });
    const c = p.com_shift_mm;
    return [
      p.blocked.length ? h("div", { class: "banner" }, "Blocked by the single-part screen: " + p.blocked.map((b) => b.tenant + " (" + b.from + ", " +
        b.extents_mm.join(" × ") + " mm) does not fit " + tail(b.segment) + "'s " + b.box_mm.join(" × ") + " mm box").join("; ")) : null,
      h("div", { class: "hsegs" }, blocks),
      h("p", { class: "small" }, c ? "If each segment weighed what its tenants add up to (" + signed(p.mass_diff_kg, 3) + " kg against the sheet together), the whole-body centre of mass would move " +
        fmt(Math.abs(c.dx), 2) + " mm " + (c.dx >= 0 ? "forward" : "back") + " and " + fmt(Math.abs(c.dz), 2) + " mm " + (c.dz >= 0 ? "up" : "down") +
        " (model zero pose). Most of that is tenant lists still thinner than the sheet's masses: compare it between plans, not against zero. Mass never changes a band or the rank." : "No centre-of-mass shift: the model was not read."),
    ];
  }

  function headBits(U, res) {
    const { h, banner } = U;
    const out = [];
    if (res.stale) out.push(banner(h("span", null, "This board is stale: an input changed since it was built. Run ", h("code", null, BUILD), " and commit the two files.")));
    const d = res.level0;
    for (const p of d.problems || []) out.push(banner(p));
    return out;
  }

  /* ---------------------------------------------------------------- page state and keys */
  function loadState(U) {
    const g = (k) => (U.pref ? U.pref("harmonia." + k) : null);
    const n = parseInt(g("rows"), 10);
    return { rows: ROWS.includes(n) ? n : 10, seg: g("seg") || null, worst: g("worst") === "1", picks: g("picks.on") ? JSON.parse(g("picks.on")) : [], zones: g("zones") !== "0", plan: g("plan") || null,
      config: g("config") ? JSON.parse(g("config")) : null };
  }
  function saveState(U, st) {
    if (!U.pref) return;
    U.pref("harmonia.rows", st.rows); U.pref("harmonia.seg", st.seg); U.pref("harmonia.worst", st.worst ? "1" : "0");
    U.pref("harmonia.picks.on", st.picks.length ? JSON.stringify(st.picks) : null); U.pref("harmonia.zones", st.zones ? "1" : "0"); U.pref("harmonia.plan", st.plan); U.pref("harmonia.config", st.config ? JSON.stringify(st.config) : null);
  }
  /** A page key listener that removes itself once the page is gone. */
  function onKeys(live, fn) {
    const typing = (t) => t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
    const k = (ev) => {
      if (!live()) { document.removeEventListener("keydown", k); return; }
      if (ev.ctrlKey || ev.metaKey || ev.altKey || ev.defaultPrevented || typing(ev.target)) return;
      fn(ev);
    };
    document.addEventListener("keydown", k);
  }
  function keyHint(U, pairs) {
    const { h } = U;
    return h("p", { class: "hkeys muted small" }, pairs.map(([k, w], i) => [i ? " · " : "", h("kbd", null, k), " " + w]));
  }

  /* ---------------------------------------------------------------- the front page */
  async function boardPage(main, live, U, cached) {
    const { h, add, api, section, banner } = U;
    const res = cached || await api("/api/ui/harmonia");
    if (!live()) return;
    if (!res.ok || !res.body) { add(main, section("sec-harmonia", h("h1", null, "Harmonia"), banner((res.body && res.body.error) || "The board did not load: " + res.status))); return; }
    const r = res.body;
    if (!r.built) { add(main, section("sec-harmonia", h("h1", null, "Harmonia"), banner(h("span", null, r.path + " does not exist yet. Run ", h("code", null, BUILD), ".")))); return; }
    const d = r.level0, pol = d.policy, c = d.counts;
    const intro = h("details", { class: "hintro" }, h("summary", null, "What Harmonia is"),
      h("p", null, h("b", null, "Harmonia"), " keeps several alternatives alive for every part of the body and checks which ones fit together, so a part is never sized in an empty segment again."),
      h("ul", null,
        h("li", null, h("b", null, "Fit-out: "), "one way to build a segment (its frame, padding and anything only it owns)."),
        h("li", null, h("b", null, "Split: "), "one way to divide a joint or shared system (battery, computer, spine modules) between segments."),
        h("li", null, h("b", null, "Body plan: "), "one fit-out per segment and one split per system that all agree. The tool builds every one; nobody writes them by hand."),
        h("li", null, h("b", null, "Level 0: "), "adds up each segment's volume against the room inside the shell. ",
          pill(U, "clear"), " up to " + (pol ? pol.fill_clear * 100 : "—") + " %, ", pill(U, "tight"), " up to " + (pol ? pol.fill_tight * 100 : "—") + " %, ",
          pill(U, "over"), " beyond; ", pill(U, "blocked"), " when one part cannot fit the segment at all. Nothing is deleted: parked plans are the next to try.")),
      h("p", { class: "muted small" }, "Bookkeeping, not placement: a plan that is clear here can still fail when its parts are placed (the next level). Every fit-out and split is proposed until Joe accepts or retires it."),
      h("p", { class: "muted small" }, "Level 0, from ", h("code", null, r.path), " (inputs " + d.inputs + "). Rebuild with ", h("code", null, BUILD), "; the board as text is ", h("code", null, r.board), "."));
    const title = h("div", { class: "htitle" }, h("h1", null, "Harmonia", h("span", { class: "sub" }, " body plans")),
      h("p", { class: "hsum" }, String(c.plans) + " body plans: ", BANDS.map((b) => [h("b", null, String(c[b])), " ", pill(U, b), " "])));
    if (!pol) { add(main, section("sec-harmonia", title, ...headBits(U, r), intro)); return; }
    if (d.stopped || !d.plans.length) {
      add(main, section("sec-harmonia", title, ...headBits(U, r), intro, d.stopped ? banner("Stopped: " + d.stopped.count + " body plans is more than max_plans " +
        d.stopped.max_plans + "; none was evaluated.") : h("p", { class: "muted" }, "No body plan.")));
      return;
    }

    const st = loadState(U);
    if (st.seg && !d.scope.includes(st.seg)) st.seg = null;
    if (st.config && !(d.configs && d.configs[st.config.seg] && d.configs[st.config.seg][st.config.i])) st.config = null;
    if (st.plan && !d.plans.some((p) => p.id === st.plan)) st.plan = null;
    const order = BODY_ORDER.filter((s) => d.scope.includes(s)).concat(d.scope.filter((s) => !BODY_ORDER.includes(s)));
    const zcols = st.zones ? order.flatMap((s) => (d.zones && d.zones[s] ? Object.keys(d.zones[s].zones).map((z) => [s, z]) : [])) : [];
    const hasZones = order.some((s) => d.zones && d.zones[s]);

    const pk = r.picks || { picks: [], on: 0, match: null, assumptions: [], studying: [], problems: [] };
    const onPicks = pk.picks.filter((p) => p.status === "picked"); // each has its own switch; an undone pick has none
    const held = onPicks.filter((p) => st.picks.includes(p.id)).map((p) => new Set(p.ids));

    const shown = () => {
      let ps = d.plans;
      if (held.length) ps = ps.filter((p) => held.every((s) => s.has(p.id)));
      if (st.config) ps = ps.filter((p) => p.pick && p.pick[st.config.seg] === st.config.i);
      if (st.seg) ps = ps.slice().sort((a, b) => (st.worst ? -1 : 1) * (a.segments[st.seg].fill_pct - b.segments[st.seg].fill_pct) || a.rank - b.rank);
      return ps;
    };
    const ps = shown();
    const rows = st.rows ? ps.slice(0, st.rows) : ps;
    const current = d.plans.find((p) => p.id === st.plan) || rows[0] || d.plans[0];
    const lead = rows[0] || d.plans[0]; // names the choices every plan shown shares, even when the picks leave none
    const set = (patch) => { Object.assign(st, patch); saveState(U, st); rerender(); };
    const pickSeg = (seg) => set({ seg: st.seg === seg ? null : seg, config: st.config && st.config.seg !== seg ? null : st.config });

    // which choices differ between the plans shown; the rest are named once above the table
    const subjects = d.subjects_in_play;
    const vary = (get, keys) => keys.filter((k) => new Set(rows.map((p) => get(p, k))).size > 1);
    const vs = vary((p, s) => p.fitouts[s], order), vj = vary((p, s) => p.splits[s], subjects);
    const fixed = order.filter((s) => !vs.includes(s) && new Set(d.plans.map((p) => p.fitouts[s])).size > 1).map((s) => [label(s), short(lead.fitouts[s])])
      .concat(subjects.filter((s) => !vj.includes(s)).map((s) => [tail(s), short(lead.splits[s])]));

    const choiceTitle = (s) => (d.subjects[s] ? d.subjects[s].summary : "");
    const head1 = h("tr", { class: "hgroup" }, h("th", { colspan: 1 }),
      vs.length + vj.length ? h("th", { colspan: vs.length + vj.length, class: "g" }, "Choices that differ") : null,
      h("th", { colspan: order.length, class: "g" }, "Segment fill (% of usable volume, one side for arms and legs)"),
      zcols.length ? h("th", { colspan: zcols.length, class: "g" }, "Zones") : null, h("th", null));
    const sortHead = (seg) => h("th", { class: "segh" + (st.seg === seg ? " on" : ""), "data-seg": seg, title: "Rank the plans by " + label(seg) + " (click again to clear)" },
      h("button", { type: "button", class: "hlink", onclick: () => pickSeg(seg) }, label(seg), st.seg === seg ? (st.worst ? " ▼" : " ▲") : ""));
    const head2 = h("tr", null, h("th", null, "#"),
      vs.map((s) => h("th", { class: "ch", title: "fit-out of " + label(s) }, label(s))), vj.map((s) => h("th", { class: "ch", title: choiceTitle(s) }, tail(s).replace(/-/g, " "))),
      order.map(sortHead), zcols.map(([s, z]) => h("th", { class: "zh", title: label(s) + " zone " + z }, z)), h("th", null, "Band"));
    const body = h("tbody", null, rows.map((p) => h("tr", { class: "b-row-" + p.band + (p.id === current.id ? " sel" : ""), "data-plan": p.id, tabindex: "0",
      onclick: (ev) => { if (!ev.target.closest("a")) set({ plan: p.id }); },
      onkeydown: (ev) => { if (ev.key === "Enter") location.hash = "#/harmonia/" + encodeURIComponent(p.id); } },
    h("td", { class: "rk" }, link(U, p.id, String(p.rank))),
    vs.map((s) => h("td", { class: "ch", title: p.fitouts[s] }, short(p.fitouts[s]))), vj.map((s) => h("td", { class: "ch", title: p.splits[s] }, short(p.splits[s]))),
    order.map((s) => fillCell(U, p.segments[s].fill_pct, p.segments[s].band, pol, { "data-seg": s, class: "fc b-" + p.segments[s].band + (st.seg === s ? " on" : "") })),
    zcols.map(([s, z]) => fillCell(U, p.segments[s].zones[z].fill_pct, p.segments[s].zones[z].band, pol, { "data-zone": s + "/" + z })),
    h("td", null, pill(U, p.band)))));
    const table = h("table", { class: "hgrid" }, h("thead", null, head1, head2), body);

    const rowsSel = h("select", { "aria-label": "Rows shown", onchange: (ev) => set({ rows: parseInt(ev.target.value, 10) }) },
      ROWS.map((n) => h("option", { value: String(n), selected: n === st.rows ? "" : null }, n ? String(n) : "all")));
    const controls = h("div", { class: "hcontrols" },
      h("label", null, "Show ", rowsSel, " of " + ps.length + (ps.length !== d.plans.length ? " (of " + d.plans.length + ")" : "") + " body plans"),
      h("span", { class: "hord" }, st.seg ? ["Ranked by ", h("b", null, label(st.seg)), ", ",
        h("button", { type: "button", class: "hflip", onclick: () => set({ worst: !st.worst }), title: "w" }, st.worst ? "worst first" : "best first"),
        " ", h("button", { type: "button", onclick: () => set({ seg: null }), title: "Esc" }, "× back to the level 0 rank")] : "Ranked by level 0: band, then worst segment fill. Choose a segment to rank by it."),
      st.config ? h("span", { class: "hfilter" }, "Only plans whose " + label(st.config.seg) + " holds contents " + (st.config.i + 1) + " ",
        h("button", { type: "button", onclick: () => set({ config: null }) }, "× clear")) : null,
      hasZones ? h("label", { class: "hz" }, h("input", { type: "checkbox", checked: st.zones ? "" : null, onchange: (ev) => set({ zones: ev.target.checked }) }), " zone columns") : null,
      onPicks.length ? h("div", { class: "hpickw", title: "The working picks, explained above; with every switch off, every plan is back" }, h("span", { class: "muted" }, "Only plans where:"),
        onPicks.map((p) => h("label", null, h("input", { type: "checkbox", "data-switch": p.id, checked: st.picks.includes(p.id) ? "" : null,
          onchange: (ev) => set({ picks: onPicks.map((q) => q.id).filter((q) => (q === p.id ? ev.target.checked : st.picks.includes(q))), config: null }) }), " " + p.title + " (" + p.plans + ")"))) : null);

    // the segment panel: the chosen segment's distinct contents, best first
    let segPanel = h("p", { class: "muted small hsegpanel" }, "Choose a segment on the body or in the table's header to rank the plans by it and list its distinct contents.");
    if (st.seg && d.configs && d.configs[st.seg]) {
      const cfgs = d.configs[st.seg].map((x, i) => [x, i]).sort((a, b) => (st.worst ? -1 : 1) * (a[0].fill_pct - b[0].fill_pct) || a[1] - b[1]);
      // what every one of the segment's contents shares is said once; each row names only what sets it apart
      const all = d.configs[st.seg];
      const sameSplit = (s) => new Set(all.map((x) => (x.splits || {})[s])).size === 1;
      const oneFitout = new Set(all.map((x) => x.fitout)).size === 1;
      const shared = (oneFitout ? ["fit-out " + short(all[0].fitout)] : []).concat(Object.keys(all[0].splits || {}).filter(sameSplit).map((s) => tail(s) + " " + short(all[0].splits[s])));
      const involved = (x) => Object.entries(x.splits || {}).filter(([s]) => !sameSplit(s)).map(([s, v]) => tail(s) + " " + short(v)).join(", ");
      segPanel = h("div", { class: "hsegpanel", "data-seg": st.seg },
        h("h2", { class: "sec" }, label(st.seg) + ": " + cfgs.length + " distinct contents, " + (st.worst ? "fullest" : "roomiest") + " first"),
        shared.length ? h("p", { class: "muted small" }, "All of them: " + shared.join(", ") + ".") : null,
        h("table", { class: "hcfg" }, h("tbody", null, cfgs.map(([x, i]) => h("tr", { class: st.config && st.config.seg === st.seg && st.config.i === i ? "sel" : null, "data-config": String(i) },
          fillCell(U, x.fill_pct, x.band, pol),
          h("td", null, oneFitout ? null : h("div", null, link(U, x.fitout, short(x.fitout))), h("div", { class: "small" }, involved(x) || (shared.length ? "as above" : "no split puts anything here")),
            h("div", { class: "small" }, fmt(x.volume_l, 2) + " of " + x.usable_l + " l · " + x.plans + " plan" + (x.plans === 1 ? "" : "s"),
              " ", h("button", { type: "button", class: "hlink", onclick: () => set({ config: { seg: st.seg, i } }) }, "show these"))))))));
    }

    const picksBox = pk.picks.length || pk.assumptions.length || pk.problems.length ? h("details", { class: "hintro hpicks", open: pk.problems.length ? "" : null },
      h("summary", null, "Working picks (" + pk.on + " on)"),
      pk.problems.map((p) => banner(p)),
      h("p", { class: "muted small" }, "Choices we work with for now. None is a decision and none removes a plan. To undo one, set its status to open in ", h("code", null, pk.file), "; the page is ", h("code", null, pk.page), "."),
      h("ul", null, pk.picks.map((p) => h("li", { "data-pick": p.id }, h("b", null, p.title), p.status === "picked" ? "" : " (undone)", ", " + p.plans + " of " + pk.total + " plans. " + p.why,
        h("div", { class: "small" }, h("i", null, "Would reopen it: "), p.reopen.join(" "))))),
      pk.assumptions.length ? h("p", { class: "small" }, h("b", null, "Working assumptions"), ", numbers for the next study. They sort no plans and change no recorded load.") : null,
      pk.assumptions.length ? h("ul", null, pk.assumptions.map((a) => h("li", { "data-assume": a.id }, h("b", null, a.title), a.status === "picked" ? "" : " (undone)", ": " + a.now + ", not " + a.was + ". " + a.why,
        h("div", { class: "small" }, h("i", null, "Would reopen it: "), a.reopen.join(" "))))) : null,
      pk.studying.length ? h("p", { class: "small" }, h("b", null, "Under study, not picks: "), pk.studying.map((s) => s.title).join("; ") + ".") : null) : null;

    // the chosen segment's slot map: which motors have room there alone, and which way their shafts can point
    const slotRows = st.seg && r.slots ? r.slots.segments[st.seg] || [] : [];
    const slotPanel = slotRows.length ? h("div", { class: "hsegpanel hslots", "data-seg": st.seg },
      h("h2", { class: "sec" }, "Which motors fit the " + label(st.seg) + ", each alone"),
      h("p", { class: "muted small" }, "Spare room in mm and the ways the shaft can point. A miss is firm; a fit is a place to start, without the drum, cables or the other parts."),
      h("table", { class: "hcfg" }, h("tbody", null, slotRows.map((x) => {
        const m = r.slots.motors[x.motor], main = x.ways.filter((w) => !/ /.test(w)), more = x.ways.length - main.length, fits = x.best_mm !== null && x.best_mm >= 0;
        return h("tr", { "data-motor": x.motor, title: m.diameter + " x " + m.length + " mm, " + m.use }, h("td", null, x.motor, h("div", { class: "muted small" }, x.region)),
          h("td", { class: "num" }, x.best_mm === null ? "no place" : signed(x.best_mm, 1)),
          h("td", { class: "small" }, fits ? main.concat(more ? [more + " slanted"] : []).join(", ") : ""));
      })))) : null;

    const side = h("aside", { class: "hside" },
      h("p", { class: "small muted hfigcap" }, "Plan ", link(U, current.id, "#" + current.rank), " ", pill(U, current.band), " drawn; click a row to draw another."),
      bodyFigure(U, d, current, st, pickSeg), legend(U, pol), segPanel, slotPanel);

    // below: what decides the ranking and the fit-outs, side by side
    const reach = Object.keys(d.reach).length ? h("table", { class: "hreach" },
      h("thead", null, h("tr", null, ["System or joint", "Split", "Status", "Plans", "Best rank", "Best worst fill", "Band", "What it puts in each segment"].map((x) => h("th", null, x)))),
      h("tbody", null, Object.entries(d.reach).flatMap(([s, rws]) => Object.entries(rws).map(([sid, x]) => h("tr", null,
        h("td", null, tail(s)), h("td", { title: d.subjects[s].splits[sid].summary }, link(U, sid, short(sid))), h("td", null, d.subjects[s].splits[sid].status),
        h("td", { class: "num" }, String(x.plans)), h("td", { class: "num" }, x.best_rank ? String(x.best_rank) : "—"),
        h("td", null, x.best_worst_fill_pct === null ? "—" : fmt(x.best_worst_fill_pct, 1) + " % (" + label(x.best_worst_segment) + ")"),
        h("td", null, x.best_band ? pill(U, x.best_band) : "no plan"),
        h("td", { class: "small" }, Object.entries(x.segments || {}).filter(([, v]) => v.adds_l).map(([seg, v]) => h("span", { class: "hadd", title: fmt(v.adds_l, 3) + " l, " + fmt(v.adds_kg, 3) + " kg; " + label(seg) + " runs " + fmt(v.fill_min_pct, 1) + " to " + fmt(v.fill_max_pct, 1) + " % in these plans" },
          label(seg) + " " + signed(v.adds_pct, 1) + " pts")))))))) : h("p", { class: "muted" }, "Nothing ranked.");
    const fos = h("table", { class: "hfos" }, h("thead", null, h("tr", null, ["Fit-out", "Segment", "Status", "What it is"].map((x) => h("th", null, x)))),
      h("tbody", null, Object.entries(d.fitouts).map(([id, f]) => h("tr", null, h("td", null, link(U, id)), h("td", null, label(f.segment)), h("td", { class: "muted small" }, f.status), h("td", { class: "small" }, f.summary)))));
    const ports = d.open_ports.length ? h("ul", { class: "hlist" }, d.open_ports.map((o) => h("li", null, link(U, o.split), " also involves ", h("b", null, tail(o.segment)),
      ", which has no fit-out yet, so nothing there is counted."))) : h("p", { class: "muted small" }, "No open ports: every segment a split involves has a fit-out.");

    const page = section("sec-harmonia hboard",
      h("header", { class: "hhead" }, title,
        h("div", { class: "hviews" }, h("a", { class: "hview on", href: "#/harmonia", "aria-current": "page" }, "Board"),
          h("a", { class: "hview", href: "#/harmonia/" + encodeURIComponent(current.id), title: "p" }, "Plan #" + current.rank + " in full")),
        keyHint(U, [["p", "selected plan in full"], ["w", "best / worst"], ["Esc", "clear the segment"], ["+ −", "rows"]])),
      ...headBits(U, r), intro, picksBox,
      h("div", { class: "hmain" }, side,
        h("div", { class: "htablew" }, controls,
          fixed.length ? h("p", { class: "muted small" }, "Every plan shown uses: " + fixed.map(([a, b]) => a + " " + b).join(", ") + ".") : null,
          d.open_ports.length ? h("p", { class: "small" }, h("b", null, "Not counted: "), "whatever the splits put in " +
            [...new Set(d.open_ports.map((o) => tail(o.segment)))].sort().join(", ") + ", which have no fit-out yet (open ports, below).") : null,
          h("div", { class: "hscroll" }, table),
          // what decides the ranking and the fit-outs, side by side, in the room beside the figure
          h("div", { class: "hpanels" },
            h("section", { class: "hpanel", "aria-label": "What decides the ranking" }, h("h2", { class: "sec" }, "What decides the ranking"),
              h("p", { class: "muted small" }, "For each split, the best plan it appears in, and what it adds to each segment it touches (points of that segment's usable volume). A split whose best plan is over is the one to rethink first."), reach),
            h("section", { class: "hpanel", "aria-label": "Fit-outs" }, h("h2", { class: "sec" }, "Fit-outs"), fos, h("h2", { class: "sec" }, "Open ports"), ports)))),
      (d.notes || []).length ? h("p", { class: "muted small" }, d.notes.join("; ")) : null);
    add(main, page);

    function rerender() { // from the response already held; the page keeps its scroll
      if (!live()) return;
      const sc = main.closest("#main"), top = sc ? sc.scrollTop : 0;
      main.replaceChildren(); boardPage(main, live, U, res);
      if (sc) sc.scrollTop = top;
    }
    if (!main.dataset.hkeys) {
      main.dataset.hkeys = "1";
      onKeys(live, (ev) => {
        const s = loadState(U);
        if (ev.key === "p") { const cur = d.plans.find((p) => p.id === s.plan) || shownTop(); location.hash = "#/harmonia/" + encodeURIComponent(cur.id); }
        else if (ev.key === "w" && s.seg) { s.worst = !s.worst; saveState(U, s); rerender(); }
        else if (ev.key === "Escape" && (s.seg || s.config)) { s.seg = null; s.config = null; saveState(U, s); rerender(); }
        else if (ev.key === "+" || ev.key === "=" || ev.key === "-") {
          const i = ROWS.indexOf(s.rows), j = Math.max(0, Math.min(ROWS.length - 1, i + (ev.key === "-" ? -1 : 1)));
          if (j !== i) { s.rows = ROWS[j]; saveState(U, s); rerender(); }
        } else return;
        ev.preventDefault();
      });
    }
    function shownTop() { const s = loadState(U); Object.assign(st, s); const x = shown(); return x[0] || d.plans[0]; }
  }

  /* ---------------------------------------------------------------- one plan, fit-out or split */
  async function itemPage(main, id, live, U) {
    const { h, add, api, section, banner } = U;
    const res = await api("/api/ui/harmonia");
    if (!live()) return;
    const back = h("a", { href: "#/harmonia", class: "hback", title: "p, b or Esc" }, "← Board");
    const crumbs = h("p", { class: "small" }, back, " / " + id);
    onKeys(live, (ev) => { if (ev.key === "p" || ev.key === "b" || ev.key === "Escape") { ev.preventDefault(); location.hash = "#/harmonia"; } });
    if (!res.ok || !res.body || !res.body.built) { add(main, section("sec-harmonia", crumbs, banner("The board did not load."))); return; }
    const r = res.body, d = r.level0;
    const plan = d.plans.find((p) => p.id === id);
    const keys = keyHint(U, [["p", "back to the board"], ["b", "board"], ["Esc", "board"]]);
    if (plan) {
      U.pref && U.pref("harmonia.plan", plan.id); // back on the board, this plan is the one drawn
      add(main, section("sec-harmonia hitem", crumbs, h("h1", null, "Body plan #" + plan.rank, h("span", { class: "sub" }, " " + id)), keys, ...headBits(U, r),
        h("div", { class: "hplanhead" },
          h("div", { class: "hplanfig" }, bodyFigure(U, d, plan, { seg: null }, (seg) => { const el = main.querySelector(".hseg[data-seg='" + seg + "']"); if (el) el.scrollIntoView({ block: "start" }); }), legend(U, d.policy)),
          h("div", null,
            h("p", null, "Rank " + plan.rank + " of " + d.plans.length + " ", pill(U, plan.band), " — worst segment " + label(plan.worst_segment) + " at " + fmt(plan.worst_fill_pct, 3) + " %."),
            h("table", { class: "hchoices" }, h("tbody", null, Object.entries(plan.splits).map(([s, v]) => h("tr", null, h("th", null, tail(s)), h("td", null, link(U, v, short(v)), " ",
              h("span", { class: "muted small" }, d.subjects[s].splits[v].summary))))))),
          planSummary(U, d, plan, (seg) => { const el = main.querySelector(".hseg[data-seg='" + seg + "']"); if (el) el.scrollIntoView({ block: "start" }); })),
        ...planDetail(U, d, plan)));
      return;
    }
    const usedBy = (pred) => d.plans.filter(pred);
    const plansList = (ps) => ps.length ? h("table", { class: "hused" }, h("tbody", null, ps.slice(0, 200).map((p) => h("tr", null, h("td", { class: "num" }, "#" + p.rank), h("td", null, link(U, p.id)), h("td", null, pill(U, p.band)),
      h("td", { class: "small" }, "worst " + label(p.worst_segment) + " " + fmt(p.worst_fill_pct, 1) + " %"))))) : h("p", { class: "muted" }, "No body plan uses it.");
    const tenantsTable = (rows) => rows.length ? h("table", { class: "hplan" },
      h("thead", null, h("tr", null, ["Tenant", "Volume (l)", "Mass (kg)", "Confidence", "Source"].map((c) => h("th", null, c)))),
      h("tbody", null, rows.map((t) => h("tr", null, h("td", null, tenantName(t)), h("td", { class: "num" }, fmt(t.volume_l, 3)), h("td", { class: "num" }, fmt(t.mass_kg, 3)),
        h("td", null, t.confidence), h("td", { class: "muted small" }, t.source || ""))))) : h("p", { class: "muted small" }, "Nothing listed.");
    if (d.fitouts[id]) {
      const f = d.fitouts[id];
      add(main, section("sec-harmonia hitem", crumbs, h("h1", null, id), keys, h("p", null, "Fit-out of " + label(f.segment) + ", " + f.status + ". " + f.summary),
        h("p", { class: "muted small" }, "Source: " + (f.source || "—") + " · file ", h("a", { href: "#/files/" + encodeURIComponent(f.file) }, f.file)),
        h("div", { class: "hcols" },
          h("section", null, h("h2", { class: "sec" }, "Its own tenants (besides the segment's allowances)"), tenantsTable(f.tenants),
            h("h2", { class: "sec" }, "Splits it can host"),
            h("ul", { class: "hlist" }, Object.entries(f.supports).map(([s, ids]) => h("li", null, tail(s) + ": ", ids.length ? ids.map((x) => [link(U, x, short(x)), " "]) : "none")))),
          h("section", null, h("h2", { class: "sec" }, "Body plans that use it"), plansList(usedBy((p) => p.fitouts[f.segment] === id))))));
      return;
    }
    const subject = Object.keys(d.subjects).find((s) => d.subjects[s].splits[id]);
    if (subject) {
      const sp = d.subjects[subject].splits[id];
      add(main, section("sec-harmonia hitem", crumbs, h("h1", null, id), keys,
        h("p", null, "Split of " + subject + ", " + sp.status + ". " + sp.summary),
        h("p", { class: "muted small" }, "Source: " + (sp.source || "—") + " · file ", h("a", { href: "#/files/" + encodeURIComponent(d.subjects[subject].file) }, d.subjects[subject].file)),
        h("div", { class: "hcols" },
          h("section", null, ...Object.entries(sp.hosts).map(([seg, rows]) => [h("h2", { class: "sec" }, "In " + label(seg) + (d.scope.includes(seg) ? "" : " (outside the scope: an open port)")), tenantsTable(rows)])),
          h("section", null, h("h2", { class: "sec" }, "Body plans that use it"), plansList(usedBy((p) => p.splits[subject] === id))))));
      return;
    }
    add(main, section("sec-harmonia", crumbs, banner(id + " is not a body plan, fit-out or split on this board.")));
  }

  async function render(main, r, live, U) {
    if (r.item) return itemPage(main, r.item, live, U);
    return boardPage(main, live, U);
  }

  window.FreyjaHarmonia = { render, shade, depth };
})();
