/*
 * The Pickers pane (docs/briefs/architecture/workbench-brief1.md, T10): the landmark picker as the repo has it, in an iframe of its own file
 * (/pickers/landmark/, tools/landmark-picker/index.html, served with a policy of its own), on the MakeHuman body from the repo, with no
 * file dialog.
 *
 * - The body: /api/ui/pickers/body hands over data/makehuman/freyja-body-v3.obj and, when it is tracked, Joe's
 *   data/makehuman/landmarks.json; the pane posts both into the picker through its one hook (a message from this origin to that frame).
 * - Save: the pane asks the picker for its picks (the same landmarks/1 document its Export button downloads) and starts the T3 action
 *   envelope.landmarks with that document as its body: `fy envelope landmarks --write` validates it again and writes landmarks.json, or
 *   refuses it; the pane shows the command's own words.
 * - Inspect: the bundles in data/envelope/cache/inspect/ (/api/ui/pickers/inspect), each with its files and whether it is older than the
 *   committed ledgers, said in words beside it; a missing cache is named with the command that writes it. "Open" fetches the bundle's files
 *   and hands them to the picker's Inspect mode, as a multiple-file select would.
 * render(main, route, live, kit) mounts into `main` and nothing else of the window (G-B9) but one message listener on the window, added once,
 * that takes only what the mounted pane's frame posts. window.FreyjaPickersView is the mounted view's handle, for the tests.
 */
(function () {
  "use strict";
  const FRAME = "/pickers/landmark/";
  const lastSave = { run: null };         // the last save's answer, kept across renders (a save rewrites a tracked file; the live refresh mounts again)
  let current = null;                     // the mounted pane: { frame, onMessage }
  window.addEventListener("message", (e) => {
    if (!current || e.origin !== location.origin || !current.frame.contentWindow || e.source !== current.frame.contentWindow) return;
    current.onMessage(e.data || {});
  });
  const mb = (n) => (n / 1048576).toFixed(n < 10485760 ? 2 : 0) + " MB";

  async function render(main, r, live, U) {
    const { h, add, api, section, pageHead, banner } = U;
    const S = { ready: false, frameReady: false, body: null, bodySent: false, inspect: null, loaded: null, picks: null, saved: null, errors: [] };
    const view = { state: () => JSON.parse(JSON.stringify({ ...S, body: S.body && { ...S.body, obj: undefined, landmarks: undefined } })) };
    window.FreyjaPickersView = view;

    const frame = h("iframe", { class: "pick-frame", src: FRAME, title: "The landmark picker (tools/landmark-picker/index.html)" });
    const bodyRow = h("div", { class: "pick-bodyrow small" }, "reading the body …");
    const saveBox = h("div", { class: "pick-result", "aria-live": "polite" });
    const inspectBox = h("div", { class: "pick-inspect" }, h("p", { class: "small muted" }, "reading the cache …"));
    const status = h("p", { class: "pick-status small muted" }, "");
    const page = section("sec-pickers",
      pageHead("Pickers", "The landmark picker on the repo's body; the inspect bundles from the cache in its Inspect mode."),
      h("div", { class: "pick-body" },
        h("div", { class: "pick-side" },
          h("h3", { class: "sec" }, "Landmark picker"),
          bodyRow,
          h("div", { class: "pick-buttons" },
            h("button", { type: "button", class: "pick-load", onclick: () => sendBody(), title: "Hand the picker the body again (leaves Inspect mode)" }, "Body"),
            h("button", { type: "button", class: "pick-save go", onclick: () => save(), title: "fy envelope landmarks --write, with the picks on its stdin" }, "Save picks")),
          saveBox,
          h("h3", { class: "sec" }, "Inspect bundles"),
          inspectBox),
        h("div", { class: "pick-right" }, status, frame)));
    main.replaceChildren(page);

    let pending = null;                   // the picks request in flight: { resolve, timer }
    current = {
      frame, onMessage: (m) => {
        if (m.type === "ready") { S.frameReady = true; if (S.body && !S.bodySent) sendBody(); }
        else if (m.type === "picks" && pending) { const p = pending; pending = null; clearTimeout(p.timer); p.resolve(m.doc); }
      },
    };
    const post = (m) => frame.contentWindow.postMessage(m, location.origin);
    function sendBody() {
      if (!S.body || !S.frameReady) return;
      post({ type: "body", obj: S.body.obj, landmarks: S.body.landmarks });
      S.bodySent = true; S.loaded = { kind: "body", mesh: S.body.mesh };
      status.textContent = S.body.mesh + (S.body.landmarks ? " with " + S.body.landmarks_path : "");
    }

    /* -- the body */
    const b = await api("/api/ui/pickers/body");
    if (!live()) return view;
    if (b.ok) {
      S.body = b.body;
      const verts = (S.body.obj.match(/^v /gm) || []).length;
      S.body.vertices = verts;
      bodyRow.replaceChildren(h("span", { class: "mono" }, S.body.mesh), ", " + verts + " vertices. ",
        S.body.landmarks ? h("span", null, "Picks from ", h("span", { class: "mono" }, S.body.landmarks_path), ".") : h("span", { class: "muted" }, S.body.landmarks_note));
      if (S.frameReady) sendBody();
    } else {
      const msg = (b.body && b.body.error) || "the body did not load (" + b.status + ")";
      S.errors.push(msg);
      bodyRow.replaceChildren(banner(msg));
    }

    /* -- save: the picker's document, through the action list */
    function paint(run) {
      if (!run) { saveBox.replaceChildren(); return; }
      if (run.started) { saveBox.replaceChildren(h("p", { class: "small muted" }, run.started)); return; }
      const word = run.error ? "refused: " + run.error : run.stopped ? "stopped" : "exit " + run.code;
      // replaceChildren takes nodes and strings only (a null would show as "null"): add() drops the empty ones
      saveBox.replaceChildren();
      add(saveBox, h("p", { class: "small" }, run.command ? [h("code", { class: "cmd" }, run.command.join(" ")), " "] : null, h("b", { class: run.code === 0 ? "pick-ok" : "pick-bad" }, word)),
        (run.lines || []).length ? h("pre", { class: "out" }, run.lines.join("\n")) : null);
    }
    paint(lastSave.run);
    function askPicks() {
      return new Promise((resolve, reject) => {
        if (pending) { clearTimeout(pending.timer); pending = null; }
        pending = { resolve, timer: setTimeout(() => { pending = null; reject(new Error("the picker did not answer")); }, 5000) };
        post({ type: "picks" });
      });
    }
    async function save() {
      let doc;
      try { doc = await askPicks(); } catch (e) { lastSave.run = { error: e.message }; paint(lastSave.run); return; }
      S.picks = doc;
      lastSave.run = { started: "fy envelope landmarks --write: started with " + Object.keys(doc.landmarks).length + " picks on its stdin; its lines are in the log pane." };
      paint(lastSave.run);
      if (U.act) U.act("envelope.landmarks", undefined, (run) => { lastSave.run = run; S.saved = run; if (current && current.frame === frame) paint(run); }, doc);
    }

    /* -- the inspect bundles */
    const ins = await api("/api/ui/pickers/inspect");
    if (!live()) return view;
    if (!ins.ok) {
      const msg = (ins.body && ins.body.error) || "the cache listing did not load (" + ins.status + ")";
      S.errors.push(msg); inspectBox.replaceChildren(banner(msg));
    } else {
      const D = S.inspect = ins.body;
      const lead = D.ledgers.newest ? h("p", { class: "small muted" }, D.ledgers.count + " committed ledgers; newest ", h("span", { class: "mono" }, D.ledgers.newest), ".") : h("p", { class: "small muted" }, "No committed ledger in data/envelope/.");
      if (D.message) inspectBox.replaceChildren(banner(D.message), lead);
      else inspectBox.replaceChildren(lead, h("ol", { class: "pick-bundles" }, D.bundles.map((bd) => h("li", { "data-bundle": bd.id },
        h("div", { class: "pick-bhead" }, h("span", { class: "mono" }, bd.path + "/"), h("span", { class: "spring" }),
          h("button", { type: "button", "data-open": bd.id, onclick: (e) => openBundle(bd, e.target) }, "Open")),
        h("div", { class: "small muted" }, bd.files.length + " files, " + mb(bd.files.reduce((s, f) => s + f.bytes, 0))),
        bd.stale ? h("div", { class: "pick-stale banner" }, "Stale: " + bd.note) : h("div", { class: "small pick-ok" }, "Not older than the committed ledgers."),
        bd.missing.length ? h("div", { class: "pick-bad small" }, "Missing: " + bd.missing.join(", ")) : null))));
    }
    async function openBundle(bd, btn) {
      btn.disabled = true;
      const total = bd.files.reduce((s, f) => s + f.bytes, 0);
      status.textContent = "fetching " + bd.files.length + " files of " + bd.path + "/, " + mb(total) + " …";
      try {
        const files = [];
        for (const f of bd.files) {
          const rr = await fetch("/api/ui/pickers/inspect/file?bundle=" + encodeURIComponent(bd.id) + "&name=" + encodeURIComponent(f.name));
          if (!rr.ok) throw new Error(f.name + ": status " + rr.status);
          files.push(new File([await rr.blob()], f.name));
        }
        if (!live()) return;
        post({ type: "bundle", files });
        S.loaded = { kind: "bundle", id: bd.id, files: files.length, stale: bd.stale };
        status.textContent = "Inspect mode: " + bd.path + "/" + (bd.stale ? " (stale: older than the committed ledgers)" : "") + ". Body returns to picking.";
      } catch (e) {
        S.errors.push(String(e.message || e)); status.textContent = "the bundle did not load: " + (e.message || e);
      } finally { btn.disabled = false; }
    }

    S.ready = true;
    return view;
  }

  window.FreyjaPickers = { render };
})();
