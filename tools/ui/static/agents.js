/*
 * The Agents tab (agent team brief 2, T8). Three pages, all from /api/ui/agents... (tools/ui/agentsview.py), which reads this clone's
 * remote-tracking refs as they are and never fetches:
 *   #/agents                    every exp/daedalus-* goal branch (phase, rounds, age, the status check's problems) and every audit/* branch
 *                               with its newest audit's top ranked findings
 *   #/agents/<goal id>          one goal's status.json: the approaches as a table, the findings as plain lines, the questions, rounds,
 *                               phase, placement, models and clock; a file that fails the status check is shown with its problems
 *   #/agents/file?ref=&path=    a file at a goal or audit branch (git show <ref>:<path>), for the links the file view cannot follow
 * app.js hands render() its page kit (U); nothing here keeps state between pages.
 */
(function () {
  "use strict";
  const enc = encodeURIComponent;
  const fileAt = (branch, path) => "#/agents/file?ref=" + enc(branch) + "&path=" + enc(path);
  const FETCH = "python tools/fy agents fetch";

  function refNote(U, d) {
    const { h } = U;
    return h("span", { class: "muted small", title: d.date }, d.branch + " @ " + String(d.commit).slice(0, 9) + ", committed " + d.age + (d.age === "just now" ? "" : " ago"));
  }

  function problemsEl(U, problems, what) {
    const { h } = U;
    if (!problems || !problems.length) return null;
    return h("div", { class: "banner" }, h("b", null, what + " (" + problems.length + ")"), h("ul", { class: "problems" }, problems.map((p) => h("li", null, p))));
  }

  /** A table cell's text with its `backticked` spans as code elements (DOM construction, no HTML). */
  function inline(U, text) {
    return String(text).split("`").map((part, i) => (i % 2 ? U.h("code", null, part) : part)).filter((x) => x !== "");
  }

  function findingsTable(U, rows) {
    const { h } = U;
    return h("table", { class: "agt audit" },
      h("thead", null, h("tr", null, ["Rank", "Criterion", "Location", "Evidence", "Severity", "Owner"].map((c) => h("th", null, c)))),
      h("tbody", null, rows.map((f) => h("tr", null, h("td", null, String(f.rank)), h("td", null, f.criterion), h("td", null, inline(U, f.location)),
        h("td", null, inline(U, f.evidence)), h("td", { class: f.severity.toLowerCase() === "high" ? "bad" : null }, f.severity), h("td", null, f.owner)))));
  }

  async function listPage(main, live, U) {
    const { h, add, api, section, banner } = U;
    const res = await api("/api/ui/agents");
    if (!live()) return;
    if (!res.ok || !res.body) { add(main, section("sec-agents", banner("The agent branches did not load: " + ((res.body && res.body.error) || res.status)))); return; }
    const d = res.body;
    const goals = d.goals.length ? h("table", { class: "agt goals" },
      h("thead", null, h("tr", null, ["Goal", "Title", "Phase", "Rounds", "Approaches", "Age", "Status check"].map((c) => h("th", null, c)))),
      h("tbody", null, d.goals.map((g) => h("tr", { "data-goal": g.goal },
        h("td", null, h("a", { href: "#/agents/" + g.goal }, g.goal)), h("td", null, g.title || "—"), h("td", null, g.phase || "—"),
        h("td", null, g.rounds === null || g.rounds === undefined ? "—" : String(g.rounds)), h("td", null, String(g.approaches)),
        h("td", { title: g.date }, g.age),
        h("td", { class: g.problems.length ? "bad" : null }, g.problems.length ? g.problems.length + " problem" + (g.problems.length > 1 ? "s" : "") : "ok")))))
      : h("p", { class: "muted" }, "No exp/daedalus-* branch in this clone's remote-tracking refs.");
    const audits = d.audits.length ? d.audits.map((a) => h("div", { class: "auditbox", "data-audit": a.branch },
      h("h3", null, a.branch, " ", a.merged ? h("span", { class: "pill" }, "merged") : h("span", { class: "pill" }, "open"), " ", refNote(U, a)),
      a.file ? h("p", null, h("a", { href: fileAt(a.branch, a.file) }, a.file), h("span", { class: "muted" }, " · " + a.total + " ranked findings" + (a.total > a.findings.length ? ", the top " + a.findings.length + " below" : ""))) : null,
      problemsEl(U, a.problems, "This audit's format problems"),
      a.findings.length ? findingsTable(U, a.findings) : null))
      : [h("p", { class: "muted" }, "No audit/* branch in this clone's remote-tracking refs.")];
    add(main, section("sec-agents",
      h("h1", null, "Agents"),
      h("p", { class: "muted small" }, "The goal and audit branches as this clone's remote-tracking refs have them; the app never fetches. To update them: ", h("code", null, FETCH), "."),
      h("h2", { class: "sec" }, "Daedalus goals"), goals,
      h("h2", { class: "sec" }, "Heimdall audits"), ...audits));
  }

  async function goalPage(main, r, live, U) {
    const { h, add, api, section, banner } = U;
    const res = await api("/api/ui/agents/goal?id=" + enc(r.goal));
    if (!live()) return;
    if (!res.ok || !res.body) { add(main, section("sec-agents", h("h1", null, r.goal), banner((res.body && res.body.error) || "The goal did not load: " + res.status))); return; }
    const d = res.body, s = d.status || {};
    const linkEls = (links) => (links || []).length ? h("div", { class: "links" }, links.map((p) => d.links[p]
      ? h("a", { href: fileAt(d.branch, p), title: p }, p.replace("experiments/" + d.goal + "/", ""))
      : h("span", { class: "bad", title: "not on " + d.branch }, p))) : null;
    const approaches = (s.approaches || []).length ? h("table", { class: "agt approaches" },
      h("thead", null, h("tr", null, ["Id", "Title", "State", "Athena", "Why"].map((c) => h("th", null, c)))),
      h("tbody", null, s.approaches.map((a) => h("tr", { "data-id": a.id },
        h("td", null, a.id), h("td", { title: a.idea || "" }, a.title, h("div", { class: "muted small" }, a.idea || "")),
        h("td", null, h("span", { class: "pill" }, a.state)), h("td", { class: a.athena === "refuted" ? "bad" : null }, a.athena || "—"),
        h("td", null, a.why || "", linkEls(a.links))))))
      : h("p", { class: "muted" }, "No approaches yet.");
    const findings = (s.findings || []).length ? h("ul", { class: "findings" }, s.findings.map((f) => h("li", null, f.text, " ",
      h("span", { class: "pill" + (f.verdict === "refuted" ? " bad" : "") }, f.verdict || "no verdict"), linkEls(f.links))))
      : h("p", { class: "muted" }, "No findings yet.");
    const questions = (s.questions || []).length ? h("ol", null, s.questions.map((q) => h("li", null, q))) : h("p", { class: "muted" }, "None.");
    const clock = s.clock && typeof s.clock === "object" ? Object.entries(s.clock) : [];
    const tot = clock.reduce((acc, [, c]) => [acc[0] + (Number(c.minutes) || 0), acc[1] + (Number(c.turns) || 0)], [0, 0]);
    const clockEl = clock.length ? h("table", { class: "agt clock" },
      h("thead", null, h("tr", null, ["Phase", "Minutes", "Turns"].map((c) => h("th", null, c)))),
      h("tbody", null, clock.map(([p, c]) => h("tr", null, h("td", null, p), h("td", null, String(c.minutes)), h("td", null, String(c.turns)))),
        h("tr", null, h("td", null, h("b", null, "total")), h("td", null, h("b", null, String(tot[0]))), h("td", null, h("b", null, String(tot[1]))))))
      : h("p", { class: "muted" }, "No clock yet.");
    const ROLE = ["daedalus", "athena"]; // the server's JSON sorts keys; roles read in the team's order
    const models = s.models && typeof s.models === "object" ? Object.entries(s.models).sort((a, b) => (ROLE.indexOf(a[0]) + 99 * (ROLE.indexOf(a[0]) < 0)) - (ROLE.indexOf(b[0]) + 99 * (ROLE.indexOf(b[0]) < 0)))
      .map(([k, v]) => k + " " + v).join(", ") : "—";
    add(main, section("sec-agents",
      h("p", { class: "small" }, h("a", { href: "#/agents" }, "Agents"), " / " + d.goal),
      h("h1", null, s.title || d.goal),
      h("p", null, refNote(U, d), " · ", h("a", { href: fileAt(d.branch, d.path) }, "status.json")),
      problemsEl(U, d.problems, "status.json fails the status check"),
      h("table", { class: "agt facts" }, h("tbody", null,
        [["Goal", d.goal], ["Phase", s.phase || "—"], ["Rounds", s.rounds === undefined ? "—" : String(s.rounds)], ["Placement", s.placement || "—"],
          ["Models", models], ["Updated at commit", s.updated_commit || "—"]].map(([k, v]) => h("tr", null, h("th", null, k), h("td", { "data-fact": k }, v))))),
      h("h2", { class: "sec" }, "Approaches"), approaches,
      h("h2", { class: "sec" }, "Findings"), findings,
      h("h2", { class: "sec" }, "Questions for Joe"), questions,
      h("h2", { class: "sec" }, "Clock"), clockEl));
  }

  async function filePage(main, r, live, U) {
    const { h, add, api, section, banner, mdEl } = U;
    const res = await api("/api/ui/agents/show?ref=" + enc(r.ref || "") + "&path=" + enc(r.path || ""));
    if (!live()) return;
    const crumbs = h("p", { class: "small" }, h("a", { href: "#/agents" }, "Agents"), " / " + (r.ref || "") + " / " + (r.path || ""));
    if (!res.ok || !res.body) { add(main, section("sec-agents", crumbs, h("h1", null, r.path || ""), banner((res.body && res.body.error) || "The file did not load: " + res.status))); return; }
    const d = res.body;
    let body;
    if (/\.md$/i.test(d.path)) body = mdEl(d.text, d.path, () => fileAt(d.branch, d.path)).el; // base: the file's own path, as the file view passes it
    else if (/\.json$/i.test(d.path)) { let t = d.text; try { t = JSON.stringify(JSON.parse(d.text), null, 2); } catch (e) { /* shown as written */ } body = h("pre", { class: "atext" }, t); }
    else body = h("pre", { class: "atext" }, d.text);
    add(main, section("sec-agents", crumbs, h("h1", null, d.path),
      h("p", { class: "muted small", title: d.date }, "At " + d.branch + " @ " + String(d.commit).slice(0, 9) + " (git show; read-only). Links inside it open main's file view."),
      body));
  }

  async function render(main, r, live, U) {
    if (r.file) return filePage(main, r, live, U);
    if (r.goal) return goalPage(main, r, live, U);
    return listPage(main, live, U);
  }

  window.FreyjaAgents = { render };
})();
