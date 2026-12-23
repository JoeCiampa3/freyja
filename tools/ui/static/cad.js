/*
 * The CAD pane (docs/briefs/architecture/workbench-brief1.md, T9): each binding in cad/bindings/ beside what the bridge and the thread say
 * of it, judged by neither this page nor the server.
 *
 * - The list: every tracked binding (/api/ui/cad/parts, tools/ui/cadview.py), one that does not parse named with its error.
 * - The STL in 3D in the CAD frame (mm, the frame's axes at its origin), parsed here (FreyjaLogic.parseStl; no vendored loader). The bytes
 *   served are hashed in the page (SHA-256) and counted, and both are set beside the sidecar's sha256 and triangle count (G-B7).
 * - The parameters by class (in, dv, dr) from the sidecar, each in_ parameter's address a link to its address page; the chord bound and
 *   its guarantee; the mass properties beside the housing segment's mass budget.
 * - Drift, work status and stamps as the thread build derived them (/api/thread/record/<id>), never re-derived here; the pane says when the
 *   generated thread is behind its inputs.
 * - The T3 cad group's buttons: status, validate, drift, pull and push. They go through the app's action list (push asks first there); the
 *   pane shows each run's exit and its own output, the bridge's words, and adds nothing to them.
 * render(main, route, live, kit) mounts into `main` and nothing else (G-B9). window.FreyjaCadView is the mounted view's handle, for the tests.
 */
(function () {
  "use strict";
  const L = window.FreyjaLogic;
  const CLASSES = [["in", "inherited from the thread"], ["dv", "design variables"], ["dr", "derived"]];
  const ACTIONS = [["cad.status", "Status", false], ["cad.validate", "Validate", true], ["cad.drift", "Drift", true], ["cad.pull", "Pull", true], ["cad.push", "Push…", true]];

  // Each part's last action, kept across renders: a pull rewrites tracked files, the app's live refresh renders the pane again, and the
  // bridge's answer must survive that. `shown` is the result box of the pane mounted now, by part.
  const lastRun = new Map();
  let shown = null;
  let threeLoading = null;
  function loadThree() { // relative: the page is served at /, so this is /vendor/three.min.js
    if (window.THREE) return Promise.resolve(window.THREE);
    if (!threeLoading) threeLoading = new Promise((res, rej) => { const s = document.createElement("script"); s.src = "vendor/three.min.js"; s.onload = () => res(window.THREE); s.onerror = () => { threeLoading = null; rej(new Error("three.js did not load")); }; document.head.append(s); });
    return threeLoading;
  }
  const hex = (buf) => Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, "0")).join("");
  /** The bridge's canonical mesh hash (tools/cad/mesh.py), which is what a sidecar's exports.stl.sha256 holds (the schema says so; it is
   * not the file's byte hash): each float32 vertex coordinate times 1/1e-4 mm, rounded half to even (numpy's rint) to int64; each triangle
   * rotated to start at its smallest vertex (winding kept); triangles sorted; sha256 of the integers, little-endian int64. */
  const SCALE = 1.0 / 1e-4;
  const rint = (x) => { const f = Math.floor(x), d = x - f; return d > 0.5 ? f + 1 : d < 0.5 ? f : (f % 2 === 0 ? f : f + 1); };
  async function meshHash(positions) {
    const n = positions.length / 9, tris = new Array(n);
    const less = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
    for (let t = 0; t < n; t++) {
      const v = [0, 1, 2].map((j) => [0, 1, 2].map((c) => rint(positions[9 * t + 3 * j + c] * SCALE)));
      let k = 0;
      for (let j = 1; j < 3; j++) if (less(v[j], v[k]) < 0) k = j;
      tris[t] = [...v[k], ...v[(k + 1) % 3], ...v[(k + 2) % 3]];
    }
    tris.sort(less);
    const dv = new DataView(new ArrayBuffer(n * 9 * 8));
    tris.forEach((row, t) => row.forEach((x, c) => dv.setBigInt64((9 * t + c) * 8, BigInt(x), true)));
    return hex(await crypto.subtle.digest("SHA-256", dv.buffer));
  }
  const num = (v, d) => (typeof v === "number" ? Number(v.toFixed(d === undefined ? 4 : d)).toString() : v === null || v === undefined ? "–" : String(v));

  async function render(main, r, live, U) {
    const { h, add, api } = U;
    const banners = h("div", { class: "cad-banners" });
    const list = h("nav", { class: "cad-parts", "aria-label": "Bindings" });
    const detail = h("div", { class: "cad-detail" });
    const sec = U.section("sec-pane sec-cad", U.pageHead("CAD", "the bindings, their sidecars and the thread's view of them"), h("div", { class: "cad-body" }, list, h("div", { class: "cad-right" }, banners, detail)));
    add(main, sec);
    const note = (text, info) => add(banners, U.banner(text, info));
    const S = { ready: false, part: null, stl: null, work: null, budget: null };
    const view = { state: () => JSON.parse(JSON.stringify(S)) };
    window.FreyjaCadView = view;

    const res = await api("/api/ui/cad/parts");
    if (!live()) return view;
    if (!res.ok || !res.body) { note("The bindings did not load: " + ((res.body && res.body.error) || res.status)); return view; }
    const parts = res.body.parts;
    const id = r.id || (parts.find((p) => p.binding) || parts[0] || {}).part;
    add(list, parts.length ? h("ol", null, parts.map((p) => h("li", null, h("a", { href: L.routeFormat({ name: "cad", id: p.part }), "data-part": p.part, "aria-current": p.part === id ? "page" : null },
      h("b", { class: "mono" }, p.part), " ", h("span", { class: "muted small" }, p.binding ? (p.binding.revision || "") : "does not parse"),
      p.sidecar ? null : h("span", { class: "cad-nosidecar small" }, p.binding ? "no sidecar yet" : "")))))
      : h("p", { class: "empty" }, "No tracked binding in cad/bindings/."));
    S.part = id || null;
    const P = parts.find((p) => p.part === id);
    if (!P) { if (id) note("No tracked binding " + id + " in cad/bindings/."); S.ready = true; return view; }
    if (P.error) note(P.binding_file + " does not parse: " + P.error);
    if (P.sidecar_error) note(P.sidecar_error);
    const B = P.binding || {}, SC = P.sidecar;

    /* -- the thread: the part's record, the work item that owns it, its segment's budget */
    const rec = await api("/api/thread/record/" + encodeURIComponent(id));
    if (!live()) return view;
    const D = rec.ok && rec.body ? rec.body.derived : null;
    const owner = D && (D.work || []).find((w) => (w.role || []).includes("owns"));
    const [wrec, srec] = await Promise.all([owner ? api("/api/thread/record/" + encodeURIComponent(owner.id)) : null, D && D.housed_in ? api("/api/thread/record/" + encodeURIComponent(D.housed_in)) : null]);
    if (!live()) return view;
    const W = wrec && wrec.ok && wrec.body ? wrec.body : null;
    const WD = W && W.derived ? W.derived.work || {} : null;
    const SEG = srec && srec.ok && srec.body && srec.body.derived ? srec.body.derived : null;
    if ((rec.body && rec.body.behind) || (W && W.behind)) note("The generated thread is behind its inputs: drift and work status below are as of the last fy thread build.", true);
    if (!rec.ok) note("The thread has no record " + id + ": no drift or work status to show.", true);
    S.work = W ? { id: W.id, status: WD.status || W.status, stamp: WD.stamp || null, pinned: !!WD.pinned, moved: (WD.moved || []).map((m) => m.address) } : null;
    const mass = SEG && SEG.budgets && SEG.budgets.mass;
    S.budget = mass ? { segment: SEG.id, target_kg: mass.target_kg, claimed_kg: mass.claimed_kg, remaining_kg: mass.remaining_kg, over: mass.over } : null;

    /* -- the page */
    const doc = (SC && SC.document) || B.document || {};
    const stlSide = SC && SC.exports && SC.exports.stl;
    const stage = h("div", { class: "cad-stage" });
    const cv = h("canvas", { class: "cad-scene", tabindex: "0", role: "img", "aria-label": "The exported STL in the CAD frame, in millimetres. Drag to turn, shift-drag to pan, wheel to zoom." });
    add(stage, cv);
    const stlRow = h("p", { class: "cad-stl small" }, stlSide ? "reading " + stlSide.path + " …" : "The sidecar names no STL export.");
    const result = h("div", { class: "cad-result", "aria-live": "polite" });
    const link = (to, text) => h("a", { href: to, class: "mono" }, text);
    const addrLink = (a) => link(L.routeFormat({ name: "address", address: a }), a);
    const row = (k, ...v) => h("tr", null, h("th", null, k), h("td", null, ...v));
    const params = (SC && SC.parameters) || (B.parameters || []);
    const byClass = CLASSES.map(([c, word]) => [c, word, params.filter((p) => p.class === c)]).filter((x) => x[2].length);
    const mp = SC && SC.mass_properties;
    add(detail,
      h("div", { class: "cad-head" }, h("h2", { class: "mono" }, id), h("span", { class: "muted" }, "revision " + (B.revision || "?") + " · " + (B.side || "?") + " side"),
        doc.name ? h("span", { class: "muted" }, "Fusion: " + doc.name + (doc.version !== undefined ? " v" + doc.version : "") + (doc.unsaved_changes ? " (unsaved changes when pulled)" : "")) : null,
        h("span", { class: "spring" }),
        h("span", { class: "cad-actions" }, ACTIONS.map(([name, word, withPart]) => h("button", { type: "button", "data-action": name, title: "fy " + name.replace(".", " ") + (withPart ? " " + id : "") + (name === "cad.push" ? " (asks you first)" : ""),
          onclick: () => start(name, withPart ? id : undefined) }, word)))),
      result,
      h("div", { class: "cad-grid" },
        h("div", { class: "cad-left" }, stage, stlRow,
          stlSide ? h("p", { class: "small" }, "Chord bound ", h("b", null, num(stlSide.chord_bound_mm) + " mm"), " against the binding's tolerance " + num(stlSide.chord_tolerance_mm) + " mm; guarantee ",
            h("b", { class: stlSide.chord_guarantee ? "cad-ok" : "cad-bad" }, stlSide.chord_guarantee ? "held" : "not held"), "; normal deviation up to " + num(stlSide.normal_deviation_deg, 2) + "°.") : null),
        h("div", { class: "cad-facts" },
          h("h3", { class: "sec" }, "Thread"),
          h("table", { class: "cad-work grid small" }, h("tbody", null,
            row("part record", rec.ok ? link(L.routeFormat({ name: "record", id }), id) : "none", rec.ok ? " · " + (rec.body.status || "?") : null),
            S.work ? [row("work item", link(L.routeFormat({ name: "record", id: S.work.id }), S.work.id)),
              row("work status", h("b", { class: S.work.status === "done" || S.work.status === "current" ? "cad-ok" : "cad-bad" }, S.work.status), S.work.pinned ? " · pinned" : ""),
              row("stamp", S.work.stamp ? h("span", { class: "mono" }, S.work.stamp) : "never stamped", " ", link(L.routeFormat({ name: "why", id: S.work.id }), "why")),
              row("drift", (WD.moved || []).length ? h("ul", { class: "cad-moved" }, WD.moved.map((m) => h("li", null, addrLink(m.address), ": ", h("span", { class: "mono" }, m.stamped), " → ", h("span", { class: "mono" }, m.current))))
                : "no consumed address moved since the stamp")]
              : row("work item", "none owns this part"))),
          h("h3", { class: "sec" }, "Mass"),
          mp ? h("table", { class: "grid small" }, h("tbody", null,
            row("mass", h("b", null, num(mp.mass_kg, 6) + " kg"), " · " + ((mp.material || {}).name || "?") + ", " + num((mp.material || {}).density_kg_m3, 1) + " kg/m³ · accuracy " + (mp.accuracy || "?")),
            row("centre of mass", h("span", { class: "mono" }, (mp.com_mm || []).map((x) => num(x, 3)).join(", ") + " mm")),
            row("inertia", h("span", { class: "mono" }, ["ixx", "iyy", "izz", "ixy", "ixz", "iyz"].map((k) => k + " " + num((mp.inertia_kgmm2 || {})[k], 3)).join(", ") + " kg mm²")),
            S.budget ? row("budget", link(L.routeFormat({ name: "record", id: S.budget.segment }), S.budget.segment), ": " + num(S.budget.claimed_kg, 6) + " kg claimed of " + num(S.budget.target_kg, 3) + " kg, " + num(S.budget.remaining_kg, 6) + " kg left",
              S.budget.over ? h("b", { class: "cad-bad" }, " · over") : "") : row("budget", "no segment mass budget in the thread"))) : h("p", { class: "empty" }, "No mass properties: the part has not been pulled."),
          h("h3", { class: "sec" }, "Parameters"),
          h("table", { class: "cad-params grid small" }, h("thead", null, h("tr", null, ["name", "class", "value", "expression", "address"].map((x) => h("th", null, x)))),
            h("tbody", null, byClass.flatMap(([c, word, ps]) => ps.map((p) => h("tr", { title: word }, h("td", { class: "mono" }, p.name), h("td", null, c),
              h("td", { class: "mono num" }, p.value !== undefined ? num(p.value) + " " + (p.unit || "") : "–"), h("td", { class: "mono small" }, p.expression || ""),
              h("td", null, p.address ? addrLink(p.address) : "")))))))));

    /* -- the actions: the app's list, the bridge's own output */
    function paint(run) {
      if (run.started) { result.replaceChildren(h("p", { class: "small muted" }, run.started + ": started; its lines are in the log pane.")); return; }
      const word = run.error ? "refused: " + run.error : run.stopped ? "stopped" : "exit " + run.code;
      // replaceChildren takes nodes and strings only (a null would show as "null"): add() drops the empty ones
      result.replaceChildren();
      add(result, h("p", { class: "small" }, run.command ? [h("code", { class: "cmd" }, run.command.join(" ")), " "] : null, h("b", { class: run.code === 0 ? "cad-ok" : "cad-bad" }, word)),
        (run.lines || []).length ? h("pre", { class: "out" }, run.lines.join("\n")) : null);
    }
    shown = { part: id, paint };
    if (lastRun.has(id)) paint(lastRun.get(id));
    function start(name, arg) {
      const part = id;
      lastRun.set(part, { started: "fy " + name.replace(".", " ") + (arg ? " " + arg : "") });
      paint(lastRun.get(part));
      if (U.act) U.act(name, arg, (run) => {
        lastRun.set(part, run);
        if (shown && shown.part === part) shown.paint(run); // this pane, or the one the live refresh mounted after it
      });
    }

    /* -- the STL: fetched, hashed, counted, drawn */
    if (stlSide) {
      try {
        const rr = await fetch("/api/ui/file?path=" + encodeURIComponent(stlSide.path) + "&raw=1");
        if (!rr.ok) throw new Error("status " + rr.status);
        const buf = await rr.arrayBuffer();
        const bytes = hex(await crypto.subtle.digest("SHA-256", buf));
        const mesh = L.parseStl(buf);
        const sha = await meshHash(mesh.positions);
        if (!live()) return view;
        S.stl = { path: stlSide.path, triangles: mesh.triangles, meshSha256: sha, byteSha256: bytes, sidecarTriangles: stlSide.triangles, sidecarSha256: stlSide.sha256,
          ok: mesh.triangles === stlSide.triangles && sha === stlSide.sha256 };
        stlRow.replaceChildren(h("span", { class: "mono" }, stlSide.path), ": ",
          h("b", { class: mesh.triangles === stlSide.triangles ? "cad-ok" : "cad-bad" }, mesh.triangles + " triangles"), " (sidecar " + stlSide.triangles + "); mesh hash ",
          h("b", { class: sha === stlSide.sha256 ? "cad-ok" : "cad-bad", title: sha }, sha.slice(0, 12)),
          sha === stlSide.sha256 ? " matches the sidecar" : " differs from the sidecar's " + String(stlSide.sha256).slice(0, 12) + ": the export changed after the pull",
          h("span", { class: "muted", title: bytes }, " (the bridge's canonical mesh hash, computed here from the served bytes; their byte sha256 is " + bytes.slice(0, 12) + ")"));
        await draw(mesh);
      } catch (e) { if (live()) stlRow.replaceChildren(h("b", { class: "cad-bad" }, stlSide.path + " did not load: " + e.message)); }
    }
    S.ready = true;
    return view;

    async function draw(mesh) {
      let THREE;
      try { THREE = await loadThree(); } catch (e) { note(e.message + ": the part is not drawn."); return; }
      if (!live()) return;
      let renderer;
      try { renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true }); renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); renderer.setClearColor(0x14161a, 1); }
      catch (e) { note("WebGL is not available here, so the part is not drawn."); return; }
      const scn = new THREE.Scene();
      scn.add(new THREE.HemisphereLight(0xdfe6f0, 0x2a2724, 1.4));
      const sun = new THREE.DirectionalLight(0xffffff, 2.4); sun.position.set(200, -150, 300); scn.add(sun);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.Float32BufferAttribute(Float32Array.from(mesh.positions), 3));
      geo.computeVertexNormals();
      geo.computeBoundingBox();
      scn.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xc9ced6, metalness: 0.35, roughness: 0.45, side: THREE.DoubleSide })));
      const box = geo.boundingBox, size = box.getSize(new THREE.Vector3()), centre = box.getCenter(new THREE.Vector3());
      const span = Math.max(size.x, size.y, size.z, 1);
      scn.add(new THREE.AxesHelper(span * 0.25)); // the CAD frame at its origin: x red, y green, z blue
      const camera = new THREE.PerspectiveCamera(30, 1, span / 1000, span * 100);
      camera.up.set(0, 0, 1);
      const orbit = { target: centre.clone(), r: span * 2.4, az: -Math.PI / 4, el: 0.35 };
      let dirty = true, raf = 0;
      const place = () => { const ce = Math.cos(orbit.el); camera.position.set(orbit.target.x + orbit.r * ce * Math.cos(orbit.az), orbit.target.y + orbit.r * ce * Math.sin(orbit.az), orbit.target.z + orbit.r * Math.sin(orbit.el)); camera.lookAt(orbit.target); dirty = true; };
      const kick = () => { if (!raf) raf = requestAnimationFrame(frame); };
      function frame() {
        raf = 0;
        if (!live() || !document.body.contains(cv)) { renderer.dispose(); return; }
        const Wd = stage.clientWidth, Hd = stage.clientHeight, pr = renderer.getPixelRatio();
        if (dirty && Wd && Hd) {
          if (cv.width !== Math.round(Wd * pr) || cv.height !== Math.round(Hd * pr)) { renderer.setSize(Wd, Hd, false); camera.aspect = Wd / Math.max(1, Hd); camera.updateProjectionMatrix(); }
          renderer.render(scn, camera); dirty = false;
        }
      }
      place(); kick();
      let drag = null;
      cv.addEventListener("pointerdown", (ev) => { cv.setPointerCapture(ev.pointerId); drag = { x: ev.clientX, y: ev.clientY, pan: ev.shiftKey || ev.button === 2 }; });
      cv.addEventListener("pointermove", (ev) => {
        if (!drag) return;
        const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
        drag.x = ev.clientX; drag.y = ev.clientY;
        if (drag.pan) { const k = orbit.r * 0.0013, right = new THREE.Vector3().subVectors(camera.position, orbit.target).cross(camera.up).normalize(); orbit.target.addScaledVector(right, dx * k).addScaledVector(camera.up, dy * k); }
        else { orbit.az -= dx * 0.008; orbit.el = Math.max(-1.5, Math.min(1.5, orbit.el + dy * 0.008)); }
        place(); kick();
      });
      cv.addEventListener("pointerup", () => { drag = null; });
      cv.addEventListener("contextmenu", (ev) => ev.preventDefault());
      cv.addEventListener("wheel", (ev) => { ev.preventDefault(); orbit.r = Math.max(span * 0.2, Math.min(span * 20, orbit.r * Math.exp(ev.deltaY * 0.001))); place(); kick(); }, { passive: false });
      if (window.ResizeObserver) { const ro = new ResizeObserver(() => { if (!document.body.contains(cv)) { ro.disconnect(); return; } dirty = true; kick(); }); ro.observe(stage); }
    }
  }

  window.FreyjaCad = Object.freeze({ render });
})();
