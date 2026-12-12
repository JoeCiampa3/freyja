/*
 * The Harmonia tab (body plans brief 1, Joe's addition): the body plan board, from /api/ui/harmonia (tools/ui/harmoniaview.py), which serves
 * the committed bodyplan/derived/level0.json and says whether it is stale. Two pages:
 *   #/harmonia          what the system is, the counts, every body plan ranked with its segment fills drawn against the clear and tight
 *                       lines, the leading plan, what decides the ranking, the fit-outs and splits, the open ports and problems
 *   #/harmonia/<id>     one body plan (bp.), fit-out (fo.) or split (sp.): its segment tables or its definition and the plans that use it
 * A segment with zones (bodyplan/zones.yaml, body plans brief 1b: the thorax inside and outside the ribcage) also shows each zone's fill
 * against the same lines, the zone of every tenant, and the fill a zone would reach if every tenant with no zone went there.
 * app.js hands render() its page kit (U); nothing here keeps state between pages, and nothing here computes a fill: every number is the
 * build's.
 */
(function () {
  "use strict";
  const BUILD = "python tools/fy bodyplan build";
  const BANDS = ["clear", "tight", "over", "blocked"];
  const SCALE = 120; // a fill bar spans 0 to 120 % of usable volume; fuller segments run off its end and say so
  const tail = (id) => String(id).split(".").slice(1).join(".");
  const short = (id) => String(id).split(".").pop();
  const fmt = (x, n) => (x === null || x === undefined ? "—" : Number(x).toFixed(n));
  const signed = (x, n) => (x > 0 ? "+" : "") + fmt(x, n);
  const link = (U, id, text) => U.h("a", { href: "#/harmonia/" + encodeURIComponent(id), title: id }, text || id);

  function pill(U, band) { return U.h("span", { class: "hpill b-" + band }, band); }

  /** One segment's fill drawn against the policy's lines; the bar's colour is the segment's band. */
  function fillBar(U, fill, band, pol, big) {
    const { h } = U;
    const w = Math.min(fill, SCALE) / SCALE * 100;
    return h("div", { class: "hbarw" + (big ? " big" : ""), title: fmt(fill, 3) + " % of usable volume (" + band + "); dashed: the clear and tight lines; solid: full" },
      h("div", { class: "hbar" },
        h("div", { class: "fill b-" + band, style: "width:" + w.toFixed(2) + "%" }),
        h("div", { class: "line", style: "left:" + (pol.fill_clear * 100 / SCALE * 100).toFixed(2) + "%" }),
        h("div", { class: "line", style: "left:" + (pol.fill_tight * 100 / SCALE * 100).toFixed(2) + "%" }),
        h("div", { class: "line full", style: "left:" + (100 / SCALE * 100).toFixed(2) + "%" })),
      h("span", { class: "lbl" }, fmt(fill, 2) + " %" + (fill > SCALE ? " ▸" : "")));
  }

  function contents(d, p, seg) {
    let rows = (d.allowances[seg] || []).slice();
    rows = rows.concat(d.fitouts[p.fitouts[seg]].tenants);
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

  /** The segment tables of one body plan. */
  function planDetail(U, d, p) {
    const { h } = U;
    const pol = d.policy;
    const blocks = d.scope.map((seg) => {
      const s = p.segments[seg];
      const rows = contents(d, p, seg);
      return h("div", { class: "hseg", "data-seg": seg },
        h("h3", null, tail(seg), " ", pill(U, s.band), " ", h("span", { class: "muted small" }, "fit-out "), link(U, p.fitouts[seg])),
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
      ...blocks,
      h("p", { class: "small" }, c ? "If each segment weighed what its tenants add up to (" + signed(p.mass_diff_kg, 3) + " kg against the sheet together), the whole-body centre of mass would move " +
        fmt(Math.abs(c.dx), 2) + " mm " + (c.dx >= 0 ? "forward" : "back") + " and " + fmt(Math.abs(c.dz), 2) + " mm " + (c.dz >= 0 ? "up" : "down") +
        " (model zero pose). Most of that is tenant lists still thinner than the sheet's masses: compare it between plans, not against zero. Mass never changes a band or the rank." : "No centre-of-mass shift: the model was not read."),
    ];
  }

  function varying(d) {
    const vs = d.scope.filter((s) => new Set(d.plans.map((p) => p.fitouts[s])).size > 1);
    const vj = d.subjects_in_play.filter((s) => new Set(d.plans.map((p) => p.splits[s])).size > 1);
    return [vs, vj];
  }

  function headBits(U, res) {
    const { h, banner } = U;
    const out = [];
    if (res.stale) out.push(banner(h("span", null, "This board is stale: an input changed since it was built. Run ", h("code", null, BUILD), " and commit the two files.")));
    const d = res.level0;
    for (const p of d.problems || []) out.push(banner(p));
    return out;
  }

  async function boardPage(main, live, U) {
    const { h, add, api, section, banner } = U;
    const res = await api("/api/ui/harmonia");
    if (!live()) return;
    if (!res.ok || !res.body) { add(main, section("sec-harmonia", h("h1", null, "Harmonia"), banner((res.body && res.body.error) || "The board did not load: " + res.status))); return; }
    const r = res.body;
    if (!r.built) { add(main, section("sec-harmonia", h("h1", null, "Harmonia"), banner(h("span", null, r.path + " does not exist yet. Run ", h("code", null, BUILD), ".")))); return; }
    const d = r.level0, pol = d.policy, c = d.counts;
    const intro = h("div", { class: "hintro" },
      h("p", null, h("b", null, "Harmonia"), " keeps several alternatives alive for every part of the body and checks which ones fit together, so a part is never sized in an empty segment again."),
      h("ul", null,
        h("li", null, h("b", null, "Fit-out: "), "one way to build a segment (its frame, padding and anything only it owns)."),
        h("li", null, h("b", null, "Split: "), "one way to divide a joint or shared system (battery, computer, spine modules) between segments."),
        h("li", null, h("b", null, "Body plan: "), "one fit-out per segment and one split per system that all agree. The tool builds every one; nobody writes them by hand."),
        h("li", null, h("b", null, "Level 0: "), "adds up each segment's volume against the room inside the shell. ",
          pill(U, "clear"), " up to " + (pol ? pol.fill_clear * 100 : "—") + " %, ", pill(U, "tight"), " up to " + (pol ? pol.fill_tight * 100 : "—") + " %, ",
          pill(U, "over"), " beyond; ", pill(U, "blocked"), " when one part cannot fit the segment at all. Nothing is deleted: parked plans are the next to try.")),
      h("p", { class: "muted small" }, "Bookkeeping, not placement: a plan that is clear here can still fail when its parts are placed (the next level). Every fit-out and split is proposed until Joe accepts or retires it."));
    if (!pol) { add(main, section("sec-harmonia", h("h1", null, "Harmonia: body plans"), ...headBits(U, r), intro)); return; }
    const summary = h("p", { class: "hsum" },
      d.scope.length + " segments in scope (" + d.scope.map(tail).join(", ") + ") · " + Object.values(d.fitouts).filter((f) => f.status !== "retired").length + " fit-outs · " +
      d.subjects_in_play.length + " systems and joints · " + c.plans + " body plans: ", ...BANDS.map((b) => [h("b", null, String(c[b])), " ", pill(U, b), " "]));
    let table;
    if (d.stopped) table = banner("Stopped: " + d.stopped.count + " body plans is more than max_plans " + d.stopped.max_plans + "; none was evaluated.");
    else if (!d.plans.length) table = h("p", { class: "muted" }, "No body plan.");
    else {
      const [vs, vj] = varying(d);
      const zcols = Object.entries(d.zones || {}).flatMap(([s, zd]) => Object.keys(zd.zones).map((z) => [s, z]));
      const fixed = d.scope.filter((s) => !vs.includes(s)).map((s) => tail(s) + " " + short(d.plans[0].fitouts[s]))
        .concat(d.subjects_in_play.filter((s) => !vj.includes(s)).map((s) => tail(s) + " " + short(d.plans[0].splits[s])));
      table = [
        fixed.length ? h("p", { class: "muted small" }, "Every body plan uses: " + fixed.join(", ") + ".") : null,
        d.open_ports.length ? h("p", { class: "small" }, h("b", null, "Not counted: "), "whatever the splits put in " +
          [...new Set(d.open_ports.map((o) => tail(o.segment)))].sort().join(", ") + ", which have no fit-out yet (open ports, below). A split that moves hardware out of the scope therefore looks roomier here than it is.") : null,
        h("table", { class: "hrank" },
          h("thead", null, h("tr", null, ["#", ...vs.map(tail), ...vj.map(tail), ...d.scope.map((s) => tail(s) + " fill"), ...zcols.map(([s, z]) => tail(s) + " " + z),
            "Band"].map((x) => h("th", null, x)))),
          h("tbody", null, d.plans.slice(0, 200).map((p) => h("tr", { class: "b-row-" + p.band, "data-plan": p.id },
            h("td", null, link(U, p.id, String(p.rank))),
            ...vs.map((s) => h("td", null, short(p.fitouts[s]))), ...vj.map((s) => h("td", null, short(p.splits[s]))),
            ...d.scope.map((s) => h("td", { class: "barcell" }, fillBar(U, p.segments[s].fill_pct, p.segments[s].band, pol))),
            ...zcols.map(([s, z]) => h("td", { class: "barcell" }, fillBar(U, p.segments[s].zones[z].fill_pct, p.segments[s].zones[z].band, pol))),
            h("td", null, pill(U, p.band)))))),
        d.plans.length > 200 ? h("p", { class: "muted small" }, "The first 200 of " + d.plans.length + " are shown; the board file lists the rest by band.") : null,
      ];
    }
    const lead = d.plans.length ? [h("h2", { class: "sec" }, "The leading body plan"),
      h("p", null, link(U, d.plans[0].id), " ", pill(U, d.plans[0].band), " — ", Object.entries(d.plans[0].splits).map(([s, v]) => tail(s) + " " + short(v)).join(", ")),
      ...planDetail(U, d, d.plans[0])] : [];
    const reach = Object.keys(d.reach).length ? h("table", { class: "hreach" },
      h("thead", null, h("tr", null, ["System or joint", "Split", "Status", "Body plans", "Best rank", "Best worst fill", "Band"].map((x) => h("th", null, x)))),
      h("tbody", null, Object.entries(d.reach).flatMap(([s, rows]) => Object.entries(rows).map(([sid, x]) => h("tr", null,
        h("td", null, tail(s)), h("td", { title: d.subjects[s].splits[sid].summary }, link(U, sid, short(sid))), h("td", null, d.subjects[s].splits[sid].status),
        h("td", null, String(x.plans)), h("td", null, x.best_rank ? String(x.best_rank) : "—"),
        h("td", null, x.best_worst_fill_pct === null ? "—" : fmt(x.best_worst_fill_pct, 1) + " % (" + tail(x.best_worst_segment) + ")"),
        h("td", null, x.best_band ? pill(U, x.best_band) : "no plan")))))) : h("p", { class: "muted" }, "Nothing ranked.");
    const fos = h("ul", { class: "hlist" }, Object.entries(d.fitouts).map(([id, f]) => h("li", null, link(U, id), " ", h("span", { class: "muted small" }, f.status), " — ", f.summary)));
    const ports = d.open_ports.length ? h("ul", { class: "hlist" }, d.open_ports.map((o) => h("li", null, link(U, o.split), " also involves ", h("b", null, tail(o.segment)),
      ", which has no fit-out yet, so nothing there is counted."))) : h("p", { class: "muted" }, "No open ports.");
    add(main, section("sec-harmonia",
      h("h1", null, "Harmonia: body plans"),
      h("p", { class: "muted small" }, "Level 0, from ", h("code", null, r.path), " (inputs " + d.inputs + "). Rebuild with ", h("code", null, BUILD), "; the board as text is ", h("code", null, r.board), "."),
      ...headBits(U, r), intro, summary,
      h("h2", { class: "sec" }, "Ranked body plans"), table, ...lead,
      h("h2", { class: "sec" }, "What decides the ranking"), h("p", { class: "muted small" }, "For each split, the best plan it appears in. A split whose best plan is over is the one to rethink first."), reach,
      h("h2", { class: "sec" }, "Fit-outs"), fos,
      h("h2", { class: "sec" }, "Open ports"), ports,
      (d.notes || []).length ? h("p", { class: "muted small" }, d.notes.join("; ")) : null));
  }

  async function itemPage(main, id, live, U) {
    const { h, add, api, section, banner } = U;
    const res = await api("/api/ui/harmonia");
    if (!live()) return;
    const crumbs = h("p", { class: "small" }, h("a", { href: "#/harmonia" }, "Harmonia"), " / " + id);
    if (!res.ok || !res.body || !res.body.built) { add(main, section("sec-harmonia", crumbs, banner("The board did not load."))); return; }
    const r = res.body, d = r.level0;
    const plan = d.plans.find((p) => p.id === id);
    if (plan) {
      add(main, section("sec-harmonia", crumbs, h("h1", null, id), ...headBits(U, r),
        h("p", null, "Rank " + plan.rank + " of " + d.plans.length + " ", pill(U, plan.band), " — worst segment " + tail(plan.worst_segment) + " at " + fmt(plan.worst_fill_pct, 3) + " %."),
        h("p", { class: "small" }, Object.entries(plan.splits).map(([s, v]) => [tail(s) + " ", link(U, v, short(v)), "; "])),
        ...planDetail(U, d, plan)));
      return;
    }
    const usedBy = (pred) => d.plans.filter(pred);
    const plansList = (ps) => ps.length ? h("ul", { class: "hlist" }, ps.map((p) => h("li", null, "rank " + p.rank + " ", link(U, p.id), " ", pill(U, p.band),
      " worst " + tail(p.worst_segment) + " " + fmt(p.worst_fill_pct, 1) + " %"))) : h("p", { class: "muted" }, "No body plan uses it.");
    const tenantsTable = (rows) => rows.length ? h("table", { class: "hplan" },
      h("thead", null, h("tr", null, ["Tenant", "Volume (l)", "Mass (kg)", "Confidence", "Source"].map((c) => h("th", null, c)))),
      h("tbody", null, rows.map((t) => h("tr", null, h("td", null, tenantName(t)), h("td", { class: "num" }, fmt(t.volume_l, 3)), h("td", { class: "num" }, fmt(t.mass_kg, 3)),
        h("td", null, t.confidence), h("td", { class: "muted small" }, t.source || ""))))) : h("p", { class: "muted small" }, "Nothing listed.");
    if (d.fitouts[id]) {
      const f = d.fitouts[id];
      add(main, section("sec-harmonia", crumbs, h("h1", null, id), h("p", null, "Fit-out of " + tail(f.segment) + ", " + f.status + ". " + f.summary),
        h("p", { class: "muted small" }, "Source: " + (f.source || "—") + " · file ", h("a", { href: "#/files/" + encodeURIComponent(f.file) }, f.file)),
        h("h2", { class: "sec" }, "Splits it can host"),
        h("ul", { class: "hlist" }, Object.entries(f.supports).map(([s, ids]) => h("li", null, tail(s) + ": ", ids.length ? ids.map((x) => [link(U, x, short(x)), " "]) : "none"))),
        h("h2", { class: "sec" }, "Its own tenants (besides the segment's allowances)"), tenantsTable(f.tenants),
        h("h2", { class: "sec" }, "Body plans that use it"), plansList(usedBy((p) => p.fitouts[f.segment] === id))));
      return;
    }
    const subject = Object.keys(d.subjects).find((s) => d.subjects[s].splits[id]);
    if (subject) {
      const sp = d.subjects[subject].splits[id];
      add(main, section("sec-harmonia", crumbs, h("h1", null, id),
        h("p", null, "Split of " + subject + ", " + sp.status + ". " + sp.summary),
        h("p", { class: "muted small" }, "Source: " + (sp.source || "—") + " · file ", h("a", { href: "#/files/" + encodeURIComponent(d.subjects[subject].file) }, d.subjects[subject].file)),
        ...Object.entries(sp.hosts).map(([seg, rows]) => [h("h2", { class: "sec" }, "In " + tail(seg) + (d.scope.includes(seg) ? "" : " (outside the scope: an open port)")), tenantsTable(rows)]),
        h("h2", { class: "sec" }, "Body plans that use it"), plansList(usedBy((p) => p.splits[subject] === id))));
      return;
    }
    add(main, section("sec-harmonia", crumbs, banner(id + " is not a body plan, fit-out or split on this board.")));
  }

  async function render(main, r, live, U) {
    if (r.item) return itemPage(main, r.item, live, U);
    return boardPage(main, live, U);
  }

  window.FreyjaHarmonia = { render };
})();
